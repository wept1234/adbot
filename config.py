from typing import List


def load_phone_numbers(filename: str = "phone_numbers.txt") -> List[str]:
    """Load phone numbers from text file"""
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            numbers = [line.strip() for line in f if line.strip()]
        return numbers
    except FileNotFoundError:
        print(f"Warning: {filename} not found. Please create it with your phone numbers.")
        return []


def load_api_credentials(filename: str = "api_credentials.txt") -> tuple:
    """Load API ID and Hash from text file"""
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            lines = [line.strip() for line in f if line.strip()]
            if len(lines) >= 2:
                return int(lines[0]), lines[1]
            else:
                raise ValueError("API credentials file must contain API_ID and API_HASH")
    except FileNotFoundError:
        print(f"Warning: {filename} not found. Please create it with your API credentials.")
        return 0, ""


class Config:
    """Main configuration class"""
    
    # Load API credentials from file
    API_ID, API_HASH = load_api_credentials()
    
    # Load phone numbers from file
    PHONE_NUMBERS = load_phone_numbers()
    
    # Source channel to forward messages from
    SOURCE_CHANNEL = "https://t.me/invaluable"
    
    # Messages to forward and their target channels
    # Format: "message_id": ["target_channel_url"]
    FORWARD_MAPPING = {
        "6": ["https://t.me/c/2256623070/12018"]
    }
    
    # Time settings
    CHANNEL_COOLDOWN_MINUTES = 60
    CHANNEL_COOLDOWN_SECONDS = CHANNEL_COOLDOWN_MINUTES * 60
    
    @property
    def send_interval_seconds(self) -> int:
        """Calculate sending interval based on accounts and cooldown"""
        if not self.PHONE_NUMBERS:
            return 300  # Default 5 minutes if no accounts
        return max(60, self.CHANNEL_COOLDOWN_SECONDS // len(self.PHONE_NUMBERS))
    
    def validate(self) -> bool:
        """Check if configuration is valid"""
        if not self.API_ID or not self.API_HASH:
            print("Error: API credentials not loaded properly")
            return False
        
        if not self.PHONE_NUMBERS:
            print("Error: No phone numbers loaded")
            return False
        
        if not self.FORWARD_MAPPING:
            print("Error: No forward mapping configured")
            return False
        
        return True