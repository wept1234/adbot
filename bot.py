from __future__ import annotations

from typing import List, Union

import asyncio
import logging

from telethon import TelegramClient, errors
from telethon.tl.types import Channel, Chat
from telethon.tl.functions.messages import ForwardMessagesRequest

from config import Config


logging.basicConfig(
    level=logging.INFO, 
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("telegram_bot")


class TelegramAccount:
    """Handles individual Telegram account operations"""

    def __init__(self, phone_number: str, api_id: int, api_hash: str):
        self.phone_number = phone_number
        self.session_name = f'session_{phone_number.replace("+", "")}'
        self.client = TelegramClient(self.session_name, api_id, api_hash)
        self.is_connected = False

    async def connect(self) -> bool:
        """Connect and authenticate the account"""
        try:
            await self.client.connect()

            if not await self.client.is_user_authorized():
                await self._authenticate()

            self.is_connected = True
            logger.info(f"Connected account: {self.phone_number}")
            return True

        except Exception as e:
            logger.error(f"Failed to connect {self.phone_number}: {e}")
            return False

    async def disconnect(self) -> None:
        """Disconnect the account"""
        if self.is_connected and self.client.is_connected():
            await self.client.disconnect()
            self.is_connected = False

    async def _authenticate(self) -> None:
        """Handle login process"""
        logger.info(f"Sending code to {self.phone_number}")
        await self.client.send_code_request(self.phone_number)

        code = input(f"Enter code for {self.phone_number}: ").strip()

        try:
            await self.client.sign_in(self.phone_number, code)
        except errors.SessionPasswordNeededError:
            password = input("Enter 2FA password: ").strip()
            await self.client.sign_in(password=password)

        logger.info(f"Successfully logged in: {self.phone_number}")

    async def get_channel(self, channel_url: str) -> Union[Channel, Chat]:
        """Get channel or chat entity"""
        entity = await self.client.get_entity(channel_url)
        if isinstance(entity, (Channel, Chat)):
            return entity
        else:
            raise TypeError(f"Entity is not a channel or chat: {type(entity)}")

    async def forward_message(self, target_url: str, source_channel: Union[Channel, Chat], message_id: int) -> bool:
        """Forward message to target"""
        try:
            if "/c/" in target_url:
                return await self._forward_to_private_channel(target_url, source_channel, message_id)
            else:
                return await self._forward_to_public_channel(target_url, source_channel, message_id)
        except Exception as e:
            logger.error(f"Forward failed to {target_url}: {e}")
            return False

    async def _forward_to_private_channel(self, target_url: str, source_channel: Union[Channel, Chat], message_id: int) -> bool:
        """Forward to private channel with topic support"""
        try:
            parts = target_url.split("/c/")[1].split("/")
            channel_id = int(parts[0])
            topic_id = int(parts[1]) if len(parts) > 1 else None

            target_channel = None
            async for dialog in self.client.iter_dialogs():
                if getattr(dialog.entity, "id", None) == channel_id:
                    target_channel = dialog.entity
                    break

            if not target_channel:
                raise ValueError(f"Cannot access channel ID {channel_id}")

            await self.client(ForwardMessagesRequest(
                from_peer=source_channel,
                to_peer=target_channel,
                id=[message_id],
                silent=False,
                drop_author=False,
                drop_media_captions=False,
                with_my_score=True,
                top_msg_id=topic_id if topic_id else None
            ))
            
            return True

        except Exception as e:
            logger.error(f"Private channel forward error: {e}")
            return False

    async def _forward_to_public_channel(self, target_url: str, source_channel: Union[Channel, Chat], message_id: int) -> bool:
        """Forward to public channel"""
        try:
            channel_name = target_url.replace("https://t.me/", "")
            target_channel = await self.client.get_entity(channel_name)
            
            await self.client.forward_messages(
                entity=target_channel,
                messages=message_id,
                from_peer=source_channel,
                silent=False
            )
            
            return True
        except Exception as e:
            logger.error(f"Public channel forward error: {e}")
            return False


class TelegramBot:
    """Main bot class with account rotation"""

    def __init__(self, config: Config):
        self.config = config
        self.accounts: List[TelegramAccount] = []
        self.current_account = 0

    async def setup(self) -> bool:
        """Initialize all accounts"""
        if not self.config.validate():
            return False

        logger.info("Setting up Telegram accounts...")

        for phone in self.config.PHONE_NUMBERS:
            account = TelegramAccount(phone, self.config.API_ID, self.config.API_HASH)
            if await account.connect():
                self.accounts.append(account)
            else:
                logger.error(f"Failed to setup account: {phone}")

        if not self.accounts:
            logger.error("No accounts connected successfully")
            return False

        logger.info(f"Setup complete: {len(self.accounts)} accounts ready")
        return True

    async def cleanup(self) -> None:
        """Disconnect all accounts"""
        for account in self.accounts:
            await account.disconnect()

    def get_next_account(self) -> TelegramAccount:
        """Get next account in rotation"""
        account = self.accounts[self.current_account]
        self.current_account = (self.current_account + 1) % len(self.accounts)
        return account

    async def forward_messages(self) -> None:
        """Forward all configured messages"""
        account = self.get_next_account()

        try:
            source_entity = await account.get_channel(self.config.SOURCE_CHANNEL)

            for message_id, target_urls in self.config.FORWARD_MAPPING.items():
                for target_url in target_urls:
                    success = await account.forward_message(target_url, source_entity, int(message_id))
                    
                    if success:
                        logger.info(f"Forwarded message {message_id} to {target_url} via {account.phone_number}")
                    else:
                        logger.error(f"Failed to forward message {message_id} to {target_url}")

        except Exception as e:
            logger.error(f"Forward batch error: {e}")

    async def run(self) -> None:
        """Main bot loop"""
        logger.info(f"Starting bot - forwarding every {self.config.send_interval_seconds} seconds")

        while True:
            try:
                await self.forward_messages()
                logger.info(f"Waiting {self.config.send_interval_seconds} seconds...")
                await asyncio.sleep(self.config.send_interval_seconds)

            except KeyboardInterrupt:
                logger.info("Bot stopped by user")
                break
            except Exception as e:
                logger.error(f"Unexpected error: {e}")
                await asyncio.sleep(60)


async def main():
    """Entry point"""
    config = Config()
    bot = TelegramBot(config)

    try:
        if await bot.setup():
            await bot.run()
        else:
            logger.error("Bot setup failed")
    finally:
        await bot.cleanup()


if __name__ == "__main__":
    asyncio.run(main())