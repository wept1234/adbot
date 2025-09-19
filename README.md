# Setup

## Required Files

Create these files in the same folder as your Python scripts:

### 1. api_credentials.txt
```
YOUR_API_ID
YOUR_API_HASH
```
**First line:** Your API ID  
**Second line:** Your API Hash

### 2. phone_numbers.txt
```
+12345678910
+12345678911
```
**Format:** One phone number per line, include country code with +

## File Structure
```
telegram_bot/
├── telegram_bot.py
├── config.py
├── api_credentials.txt
├── phone_numbers.txt
└── setup_instructions.md
```

## Installation

1. Install required package:
```bash
pip install telethon
```

2. Create the text files above with your credentials

3. Run the bot:
```bash
python bot.py
```

## Configuration

Edit `config.py` to change:
- `SOURCE_CHANNEL`: Channel to forward messages from
- `FORWARD_MAPPING`: Which messages to forward where
- `CHANNEL_COOLDOWN_MINUTES`: Time between forwards

## First Run

The bot will ask for verification codes for each phone number (and maybe 2FA passwords). Enter them when prompted.