"""
MT5 Connection Module
Handles connection to MetaTrader 5 (Exness Real)
"""

import MetaTrader5 as mt5
import getpass
import sys
from typing import Optional


def mt5_connect(
    login: Optional[int] = None,
    password: Optional[str] = None,
    server: Optional[str] = None,
    interactive: bool = False
) -> bool:
    """
    Initialize and connect to MetaTrader 5.
    
    If MT5 is already running and logged in, it will use the existing session.
    
    Args:
        login: MT5 account login (optional)
        password: MT5 account password (optional)
        server: MT5 server name (optional)
        interactive: If True, prompts for credentials if not provided
    
    Returns:
        True if connection successful
    """
    # Initialize MT5
    if not mt5.initialize():
        print("❌ MT5 initialization failed")
        print(f"Error: {mt5.last_error()}")
        print("\n💡 Make sure MetaTrader 5 is running and logged into your account.")
        sys.exit(1)

    print("✅ MT5 initialized")
    
    # Check if already logged in
    account_info = mt5.account_info()
    if account_info is not None:
        print(f"✅ Using existing session: Account {account_info.login} on {account_info.server}")
        return True

    # If not logged in, try to login with provided or prompted credentials
    if interactive:
        if login is None:
            login = int(input("Login: "))
        if password is None:
            password = getpass.getpass("Password: ")
        if server is None:
            server = input("Server: ")

    # Login to account
    if login and password and server:
        authorized = mt5.login(login=login, password=password, server=server)
        if not authorized:
            print(f"❌ Login failed: {mt5.last_error()}")
            sys.exit(1)
        print(f"✅ Logged into {server} (Account: {login})")
    
    return True


def mt5_disconnect() -> None:
    """Shutdown MT5 connection."""
    mt5.shutdown()
    print("✅ MT5 disconnected")


def get_account_info() -> dict:
    """Get current account information."""
    account_info = mt5.account_info()
    if account_info is None:
        return {}
    
    return {
        'login': account_info.login,
        'server': account_info.server,
        'balance': account_info.balance,
        'equity': account_info.equity,
        'currency': account_info.currency,
        'leverage': account_info.leverage
    }
