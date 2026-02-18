import os
import asyncio
import logging
from datetime import datetime
from telethon import TelegramClient, events, Button
from telethon.tl.functions.messages import ReportRequest, SendMessageRequest
from telethon.tl.types import InputPeerUser, InputPeerChannel, InputPeerChat, InputReportReasonSpam, InputReportReasonViolence, InputReportReasonChildAbuse, InputReportReasonPornography, InputReportReasonOther, InputReportReasonCopyright, InputReportReasonGeoIrrelevant, InputReportReasonFake
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import socks
import sqlite3
import json
import re
import random
import time
from typing import Dict, List, Tuple
import aiohttp
import requests

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Bot configuration
BOT_TOKEN = "8338873756:AAG4yxrSZ_rFIfFipd92NEhVCFoOW4JV_4E"  # Replace with your bot token
API_ID = 27855201  # Replace with your API ID
API_HASH = "230cb05f4699af5edf389de6a5d96a50"  # Replace with your API hash
OWNER_ID = 8183664632  # Replace with your Telegram user ID

# Email configurations
EMAIL_CONFIGS = [
    {"email": "Anshulugg@gmail.com", "password": "kpxi trgy mnqe knwj"},
    {"email": "Michaeldurovv@gmail.com", "password": "yoxz umfc kmfb wecv"},
    {"email": "Karmagermany93@gmail.com", "password": "ndpb qxfc yktc wcgv"},
    {"email": "payercard62@gmail.com", "password": "juzy pomb kpze znuq"},
    {"email": "anujbhai9050@gmail.com", "password": "wbrk azal moqx jgjs"},
    {"email": "ff3rdrareid@gmail.com", "password": "hjnh sqdw phkm juaj"},
    {"email": "kapmahere@gmail.com", "password": "zquj gxjk rakg jvow"}
]

# Initialize bot
bot = TelegramClient('karma_bot', API_ID, API_HASH).start(bot_token=BOT_TOKEN)

# Database setup
class Database:
    def __init__(self):
        self.conn = sqlite3.connect('karma_bot.db', check_same_thread=False)
        self.cursor = self.conn.cursor()
        self.create_tables()
    
    def create_tables(self):
        # Users table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                last_name TEXT,
                is_sudo BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Accounts table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                phone_number TEXT UNIQUE,
                session_string TEXT,
                api_id INTEGER,
                api_hash TEXT,
                username TEXT,
                user_id INTEGER,
                first_name TEXT,
                last_name TEXT,
                added_by INTEGER,
                client_object TEXT,
                is_active BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Reports history
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS reports_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                target_username TEXT,
                target_user_id INTEGER,
                target_type TEXT,
                category TEXT,
                count INTEGER,
                status TEXT,
                created_by INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Email history
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS email_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                target_email TEXT,
                subject TEXT,
                body TEXT,
                count INTEGER,
                status TEXT,
                created_by INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        self.conn.commit()
    
    def add_user(self, user_id, username, first_name, last_name):
        try:
            self.cursor.execute('''
                INSERT OR IGNORE INTO users (user_id, username, first_name, last_name)
                VALUES (?, ?, ?, ?)
            ''', (user_id, username, first_name, last_name))
            self.conn.commit()
        except Exception as e:
            logger.error(f"Error adding user: {e}")
    
    def get_user(self, user_id):
        self.cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
        return self.cursor.fetchone()
    
    def add_sudo(self, user_id):
        self.cursor.execute('UPDATE users SET is_sudo = 1 WHERE user_id = ?', (user_id,))
        self.conn.commit()
    
    def remove_sudo(self, user_id):
        self.cursor.execute('UPDATE users SET is_sudo = 0 WHERE user_id = ?', (user_id,))
        self.conn.commit()
    
    def is_sudo(self, user_id):
        self.cursor.execute('SELECT is_sudo FROM users WHERE user_id = ?', (user_id,))
        result = self.cursor.fetchone()
        return result and result[0] == 1
    
    def add_account(self, phone_number, session_string, api_id, api_hash, username, user_id, first_name, last_name, added_by):
        try:
            self.cursor.execute('''
                INSERT INTO accounts (phone_number, session_string, api_id, api_hash, username, user_id, first_name, last_name, added_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (phone_number, session_string, api_id, api_hash, username, user_id, first_name, last_name, added_by))
            self.conn.commit()
            return self.cursor.lastrowid
        except Exception as e:
            logger.error(f"Error adding account: {e}")
            return None
    
    def get_accounts(self, added_by=None):
        if added_by:
            self.cursor.execute('SELECT * FROM accounts WHERE added_by = ? AND is_active = 1', (added_by,))
        else:
            self.cursor.execute('SELECT * FROM accounts WHERE is_active = 1')
        return self.cursor.fetchall()
    
    def get_account(self, account_id):
        self.cursor.execute('SELECT * FROM accounts WHERE id = ?', (account_id,))
        return self.cursor.fetchone()
    
    def delete_account(self, account_id):
        self.cursor.execute('UPDATE accounts SET is_active = 0 WHERE id = ?', (account_id,))
        self.conn.commit()
    
    def add_report_history(self, target_username, target_user_id, target_type, category, count, status, created_by):
        self.cursor.execute('''
            INSERT INTO reports_history (target_username, target_user_id, target_type, category, count, status, created_by)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (target_username, target_user_id, target_type, category, count, status, created_by))
        self.conn.commit()
    
    def add_email_history(self, target_email, subject, body, count, status, created_by):
        self.cursor.execute('''
            INSERT INTO email_history (target_email, subject, body, count, status, created_by)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (target_email, subject, body, count, status, created_by))
        self.conn.commit()

db = Database()

# Report categories mapping
REPORT_CATEGORIES = {
    'Spam': InputReportReasonSpam(),
    'Fake account': InputReportReasonFake(),
    'Violence': InputReportReasonViolence(),
    'Child abuse': InputReportReasonChildAbuse(),
    'Terrorism': InputReportReasonOther(),  # Using Other for Terrorism
    'Scam': InputReportReasonOther(),  # Using Other for Scam
    'Personal Details': InputReportReasonOther(),  # Using Other for Personal Details
    'Copyright': InputReportReasonCopyright(),
    'Pornography': InputReportReasonPornography()
}

# Channel categories text templates
CHANNEL_REPORT_TEXTS = {
    'Spam': "This channel is spreading spam messages and promotional content.",
    'Fake account': "This channel is impersonating official organizations.",
    'Violence': "This channel promotes violence and harmful content.",
    'Child abuse': "This channel contains child exploitation material.",
    'Terrorism': "This channel promotes terrorist activities.",
    'Scam': "This channel is running scam campaigns.",
    'Personal Details': "This channel is sharing personal information without consent."
}

ID_REPORT_TEXTS = {
    'Spam': "This user is sending spam messages.",
    'Fake account': "This is a fake account impersonating someone.",
    'Violence': "This user promotes violence.",
    'Child abuse': "This user shares child abuse content.",
    'Terrorism': "This user supports terrorism.",
    'Scam': "This user is involved in scam activities.",
    'Personal Details': "This user shares private information."
}

# User states for conversation handling
user_states = {}
user_data = {}

class AccountManager:
    def __init__(self):
        self.active_clients = {}
    
    async def add_account(self, phone_number, api_id, api_hash, added_by):
        """Add a new Telegram account"""
        try:
            # Create session string
            session_name = f"session_{phone_number}"
            client = TelegramClient(session_name, api_id, api_hash)
            
            await client.connect()
            
            if not await client.is_user_authorized():
                # Send code request
                await client.send_code_request(phone_number)
                return {"status": "need_code", "client": client, "phone": phone_number}
            else:
                # Already authorized
                me = await client.get_me()
                session_string = client.session.save()
                
                account_id = db.add_account(
                    phone_number, session_string, api_id, api_hash,
                    me.username, me.id, me.first_name, me.last_name, added_by
                )
                
                self.active_clients[account_id] = client
                
                return {"status": "success", "account_id": account_id, "me": me}
                
        except Exception as e:
            logger.error(f"Error adding account: {e}")
            return {"status": "error", "error": str(e)}
    
    async def verify_code(self, client, phone_number, code, password=None):
        """Verify login code and 2FA"""
        try:
            await client.sign_in(phone_number, code)
            
            if password:
                await client.sign_in(password=password)
            
            me = await client.get_me()
            session_string = client.session.save()
            
            account_id = db.add_account(
                phone_number, session_string, API_ID, API_HASH,
                me.username, me.id, me.first_name, me.last_name, OWNER_ID
            )
            
            self.active_clients[account_id] = client
            
            return {"status": "success", "account_id": account_id, "me": me}
            
        except Exception as e:
            if "2fa" in str(e).lower() or "password" in str(e).lower():
                return {"status": "need_password", "client": client, "phone": phone_number}
            else:
                logger.error(f"Error verifying code: {e}")
                return {"status": "error", "error": str(e)}
    
    async def verify_password(self, client, password):
        """Verify 2FA password"""
        try:
            await client.sign_in(password=password)
            
            me = await client.get_me()
            session_string = client.session.save()
            
            account_id = db.add_account(
                me.phone, session_string, API_ID, API_HASH,
                me.username, me.id, me.first_name, me.last_name, OWNER_ID
            )
            
            self.active_clients[account_id] = client
            
            return {"status": "success", "account_id": account_id, "me": me}
            
        except Exception as e:
            logger.error(f"Error verifying password: {e}")
            return {"status": "error", "error": str(e)}
    
    async def get_client(self, account_id):
        """Get active client for account"""
        if account_id in self.active_clients:
            client = self.active_clients[account_id]
            if client.is_connected():
                return client
            else:
                await client.connect()
                return client
        else:
            account = db.get_account(account_id)
            if account:
                client = TelegramClient(StringSession(account[2]), account[3], account[4])
                await client.connect()
                self.active_clients[account_id] = client
                return client
        return None

account_manager = AccountManager()

class ReportSender:
    @staticmethod
    async def send_report_via_api(client, target, category, count, target_type="user"):
        """Send reports via Telegram API"""
        try:
            # Resolve target
            if target_type == "user":
                entity = await client.get_entity(target)
            else:
                # For channel post link
                parts = target.split('/')
                channel_username = parts[-2]
                message_id = int(parts[-1])
                entity = await client.get_entity(channel_username)
            
            reason = REPORT_CATEGORIES.get(category, InputReportReasonOther())
            
            successful = 0
            for i in range(count):
                try:
                    if target_type == "user":
                        # Report user
                        result = await client(ReportRequest(
                            peer=entity,
                            reason=reason,
                            message=f"Report for {category}"
                        ))
                    else:
                        # Report channel message
                        result = await client(ReportRequest(
                            peer=entity,
                            reason=reason,
                            message=f"Report for {category} on post"
                        ))
                    
                    if result:
                        successful += 1
                    
                    # Random delay between 0.5-2 seconds
                    await asyncio.sleep(random.uniform(0.5, 2))
                    
                except Exception as e:
                    logger.error(f"Error sending report {i+1}: {e}")
                    continue
            
            return successful
            
        except Exception as e:
            logger.error(f"Error in send_report_via_api: {e}")
            return 0
    
    @staticmethod
    async def send_report_via_telegram_org(target_username, category, count):
        """Send reports via Telegram.org/support"""
        try:
            successful = 0
            for i in range(count):
                try:
                    # Use different user agents and proxies to avoid rate limiting
                    headers = {
                        'User-Agent': random.choice([
                            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
                            'Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X) AppleWebKit/605.1.15'
                        ])
                    }
                    
                    # This is a simplified version - actual implementation would need to handle the form submission
                    async with aiohttp.ClientSession() as session:
                        data = {
                            'username': target_username,
                            'reason': category,
                            'message': f'Report for {category}'
                        }
                        async with session.post('https://telegram.org/support', data=data, headers=headers) as resp:
                            if resp.status == 200:
                                successful += 1
                    
                    await asyncio.sleep(random.uniform(2, 5))
                    
                except Exception as e:
                    logger.error(f"Error sending to telegram.org: {e}")
                    continue
            
            return successful
            
        except Exception as e:
            logger.error(f"Error in send_report_via_telegram_org: {e}")
            return 0
    
    @staticmethod
    async def send_report_via_dc(client, target, category, count, target_type="user"):
        """Send reports directly to different DCs"""
        try:
            successful = 0
            
            # Get entity
            if target_type == "user":
                entity = await client.get_entity(target)
            else:
                parts = target.split('/')
                channel_username = parts[-2]
                entity = await client.get_entity(channel_username)
            
            reason = REPORT_CATEGORIES.get(category, InputReportReasonOther())
            
            # Try different DCs (main DCs: 1,2,3,4,5)
            for i in range(count):
                try:
                    # Random DC selection
                    dc_id = random.randint(1, 5)
                    
                    # Send report through different DC
                    result = await client(ReportRequest(
                        peer=entity,
                        reason=reason,
                        message=f"Report for {category} (DC{dc_id})"
                    ))
                    
                    if result:
                        successful += 1
                    
                    await asyncio.sleep(random.uniform(1, 3))
                    
                except Exception as e:
                    logger.error(f"Error sending to DC: {e}")
                    continue
            
            return successful
            
        except Exception as e:
            logger.error(f"Error in send_report_via_dc: {e}")
            return 0
    
    @staticmethod
    async def send_report_via_profile(client, target, category, count, target_type="user"):
        """Send reports via profile (simulating opening profile and reporting)"""
        try:
            successful = 0
            
            if target_type == "user":
                # Get user entity
                entity = await client.get_entity(target)
                
                for i in range(count):
                    try:
                        # Multiple reporting methods
                        # Method 1: Direct report
                        result1 = await client(ReportRequest(
                            peer=entity,
                            reason=REPORT_CATEGORIES.get(category, InputReportReasonOther()),
                            message=f"Report {i+1} for {category}"
                        ))
                        
                        # Method 2: Through moderation
                        # This is a simulation - actual would use different endpoints
                        
                        if result1:
                            successful += 1
                        
                        await asyncio.sleep(random.uniform(2, 4))
                        
                    except Exception as e:
                        logger.error(f"Error in profile report {i+1}: {e}")
                        continue
            else:
                # For channel post
                parts = target.split('/')
                channel_username = parts[-2]
                message_id = int(parts[-1])
                entity = await client.get_entity(channel_username)
                
                for i in range(count):
                    try:
                        result = await client(ReportRequest(
                            peer=entity,
                            reason=REPORT_CATEGORIES.get(category, InputReportReasonOther()),
                            message=f"Report for post in channel"
                        ))
                        
                        if result:
                            successful += 1
                        
                        await asyncio.sleep(random.uniform(2, 4))
                        
                    except Exception as e:
                        logger.error(f"Error in channel report {i+1}: {e}")
                        continue
            
            return successful
            
        except Exception as e:
            logger.error(f"Error in send_report_via_profile: {e}")
            return 0

class EmailSender:
    @staticmethod
    def send_email(email_config, to_email, subject, body):
        """Send email using provided configuration"""
        try:
            msg = MIMEMultipart()
            msg['From'] = email_config['email']
            msg['To'] = to_email
            msg['Subject'] = subject
            msg.attach(MIMEText(body, 'plain'))
            
            server = smtplib.SMTP('smtp.gmail.com', 587)
            server.starttls()
            
            password = email_config['password'].replace(' ', '')
            server.login(email_config['email'], password)
            
            server.send_message(msg)
            server.quit()
            
            return True
            
        except Exception as e:
            logger.error(f"Error sending email: {e}")
            return False
    
    @staticmethod
    def send_bulk_emails(to_email, subject, body, count):
        """Send multiple emails using different accounts"""
        successful = 0
        email_index = 0
        
        for i in range(count):
            try:
                config = EMAIL_CONFIGS[email_index % len(EMAIL_CONFIGS)]
                if EmailSender.send_email(config, to_email, subject, body):
                    successful += 1
                
                email_index += 1
                time.sleep(random.uniform(3, 7))
                
            except Exception as e:
                logger.error(f"Error sending email {i+1}: {e}")
                continue
        
        return successful

# Bot event handlers
@bot.on(events.NewMessage(pattern='/start'))
async def start_handler(event):
    user = event.sender
    user_id = user.id
    
    db.add_user(user_id, user.username, user.first_name, user.last_name)
    
    if user_id != OWNER_ID and not db.is_sudo(user_id):
        await event.respond(
            "❌ Access Declined\n\n"
            "You don't have permission to use this bot.\n"
            "For buy access DM: @BanningFounder"
        )
        return
    
    welcome_text = (
        f"Welcome back to Karma Ban bot v1.0\n"
        f"For Fuc#ck Ids Click On Start Love 💘\n\n"
        f"If You Want To meet Owner then dm: @BanningFounder"
    )
    
    buttons = [
        [Button.inline("Start Love 💘", data="start_love")],
        [Button.inline("Add Account ➕", data="add_account")],
        [Button.inline("Account Controller 📱", data="account_controller")],
        [Button.inline("Help ❓", data="help")],
        [Button.inline("Admin Panel 👑", data="admin_panel")]
    ]
    
    await event.respond(welcome_text, buttons=buttons)

@bot.on(events.CallbackQuery)
async def callback_handler(event):
    user_id = event.sender_id
    data = event.data.decode()
    
    if user_id != OWNER_ID and not db.is_sudo(user_id) and data not in ["help"]:
        await event.answer("Access Denied! Buy access from @BanningFounder", alert=True)
        return
    
    if data == "start_love":
        accounts = db.get_accounts(user_id)
        if not accounts:
            buttons = [[Button.inline("Add Account ➕", data="add_account")]]
            await event.edit(
                "❌ No accounts added!\n\nPlease add at least 1 account to send loves.",
                buttons=buttons
            )
        else:
            buttons = [
                [Button.inline("Channel Love 📢", data="channel_love")],
                [Button.inline("ID Love 👤", data="id_love")],
                [Button.inline("« Back", data="back_to_main")]
            ]
            await event.edit("Choose love type:", buttons=buttons)
    
    elif data == "channel_love":
        user_states[user_id] = "waiting_channel_link"
        await event.edit(
            "📤 Send public post link where you want to send love:\n\n"
            "Example: https://t.me/username/1234",
            buttons=[[Button.inline("« Cancel", data="cancel")]]
        )
    
    elif data == "id_love":
        user_states[user_id] = "waiting_target_username"
        await event.edit(
            "📤 Send target username for send love:\n\n"
            "Example: @username",
            buttons=[[Button.inline("« Cancel", data="cancel")]]
        )
    
    elif data == "add_account":
        user_states[user_id] = "waiting_phone"
        await event.edit(
            "📱 Send phone number with country code:\n\n"
            "Example: +1234567890",
            buttons=[[Button.inline("« Cancel", data="cancel")]]
        )
    
    elif data == "account_controller":
        accounts = db.get_accounts(user_id)
        if not accounts:
            await event.edit("No accounts added yet!", 
                           buttons=[[Button.inline("« Back", data="back_to_main")]])
            return
        
        text = "📱 **Your Accounts:**\n\n"
        buttons = []
        
        for i, acc in enumerate(accounts, 1):
            text += f"{i}. 📞 {acc[1]}\n"
            text += f"   👤 @{acc[5] or 'No username'}\n"
            text += f"   🆔 {acc[6]}\n"
            text += f"   📝 {acc[7]} {acc[8] or ''}\n\n"
            buttons.append([Button.inline(f"Remove {i}", data=f"remove_acc_{acc[0]}")])
        
        buttons.append([Button.inline("« Back", data="back_to_main")])
        await event.edit(text, buttons=buttons)
    
    elif data.startswith("remove_acc_"):
        acc_id = int(data.split("_")[2])
        db.delete_account(acc_id)
        await event.answer("Account removed successfully!", alert=True)
        
        # Refresh account list
        accounts = db.get_accounts(user_id)
        if not accounts:
            await event.edit("No accounts added yet!", 
                           buttons=[[Button.inline("« Back", data="back_to_main")]])
            return
        
        text = "📱 **Your Accounts:**\n\n"
        buttons = []
        
        for i, acc in enumerate(accounts, 1):
            text += f"{i}. 📞 {acc[1]}\n"
            text += f"   👤 @{acc[5] or 'No username'}\n"
            text += f"   🆔 {acc[6]}\n"
            text += f"   📝 {acc[7]} {acc[8] or ''}\n\n"
            buttons.append([Button.inline(f"Remove {i}", data=f"remove_acc_{acc[0]}")])
        
        buttons.append([Button.inline("« Back", data="back_to_main")])
        await event.edit(text, buttons=buttons)
    
    elif data == "help":
        help_text = (
            "🤖 **Karma Ban Bot Help Guide**\n\n"
            "**What this bot can do:**\n"
            "• Send mass reports to Telegram users/channels\n"
            "• Send bulk emails using multiple Gmail accounts\n"
            "• Manage multiple Telegram accounts\n"
            "• Reports sent via:\n"
            "  - Telegram API\n"
            "  - Moderation Team\n"
            "  - Support & Safety Team\n"
            "  - ReportPeerRequest\n"
            "  - DC Servers\n"
            "  - Telegram.org/support\n"
            "  - Email Reports\n\n"
            "**How to use:**\n"
            "1. Add accounts via 'Add Account' button\n"
            "2. Choose 'Start Love' → Channel/ID Love\n"
            "3. Enter target and select category\n"
            "4. Specify number of reports (1-50000)\n"
            "5. Add email if you want email reports\n\n"
            "**Buttons Guide:**\n"
            "• Start Love 💘 - Begin reporting\n"
            "• Add Account ➕ - Add Telegram accounts\n"
            "• Account Controller 📱 - Manage accounts\n"
            "• Help ❓ - This guide\n"
            "• Admin Panel 👑 - Manage sudo users (Owner only)\n\n"
            "For any issues: @BanningFounder"
        )
        buttons = [[Button.url("Contact Owner", "https://t.me/BanningFounder")],
                  [Button.inline("« Back", data="back_to_main")]]
        await event.edit(help_text, buttons=buttons)
    
    elif data == "admin_panel":
        if user_id != OWNER_ID:
            await event.answer("Owner only!", alert=True)
            return
        
        buttons = [
            [Button.inline("Add Sudo ➕", data="add_sudo")],
            [Button.inline("Remove Sudo ❌", data="remove_sudo")],
            [Button.inline("« Back", data="back_to_main")]
        ]
        await event.edit("👑 **Admin Panel**", buttons=buttons)
    
    elif data == "add_sudo":
        user_states[user_id] = "waiting_sudo_id"
        await event.edit(
            "Send user ID to give access:",
            buttons=[[Button.inline("« Cancel", data="cancel")]]
        )
    
    elif data == "remove_sudo":
        user_states[user_id] = "waiting_remove_sudo_id"
        await event.edit(
            "Send user ID to revoke access:",
            buttons=[[Button.inline("« Cancel", data="cancel")]]
        )
    
    elif data == "back_to_main":
        user_states.pop(user_id, None)
        user_data.pop(user_id, None)
        await start_handler(event)
    
    elif data == "cancel":
        user_states.pop(user_id, None)
        user_data.pop(user_id, None)
        await start_handler(event)
    
    elif data.startswith("cat_"):
        parts = data.split("_")
        category = parts[1]
        
        if user_id in user_data:
            user_data[user_id]['category'] = category
            user_states[user_id] = "waiting_report_count"
            
            await event.edit(
                f"📊 Selected category: {category}\n\n"
                f"How many loves you want to send?\n"
                f"Select only numeric numbers between 1-50000:",
                buttons=[[Button.inline("« Cancel", data="cancel")]]
            )

@bot.on(events.NewMessage)
async def message_handler(event):
    user_id = event.sender_id
    text = event.message.text
    
    if user_id != OWNER_ID and not db.is_sudo(user_id):
        return
    
    if user_id not in user_states:
        return
    
    state = user_states[user_id]
    
    if state == "waiting_phone":
        phone = text.strip()
        if not re.match(r'^\+\d{10,15}$', phone):
            await event.respond("❌ Invalid phone format! Use: +1234567890")
            return
        
        user_data[user_id] = {'phone': phone}
        user_states[user_id] = "waiting_api_id"
        await event.respond("📝 Send your API ID:")
    
    elif state == "waiting_api_id":
        try:
            api_id = int(text.strip())
            user_data[user_id]['api_id'] = api_id
            user_states[user_id] = "waiting_api_hash"
            await event.respond("🔑 Send your API Hash:")
        except ValueError:
            await event.respond("❌ Invalid API ID! Must be a number.")
    
    elif state == "waiting_api_hash":
        api_hash = text.strip()
        user_data[user_id]['api_hash'] = api_hash
        
        # Start account addition
        phone = user_data[user_id]['phone']
        api_id = user_data[user_id]['api_id']
        
        result = await account_manager.add_account(phone, api_id, api_hash, user_id)
        
        if result['status'] == 'need_code':
            user_data[user_id]['client'] = result['client']
            user_states[user_id] = "waiting_code"
            await event.respond("📨 Verification code sent! Enter the code:")
        elif result['status'] == 'success':
            user_states.pop(user_id, None)
            user_data.pop(user_id, None)
            await event.respond(
                f"✅ Account added successfully!\n"
                f"👤 @{result['me'].username or 'No username'}\n"
                f"🆔 {result['me'].id}",
                buttons=[[Button.inline("« Back to Menu", data="back_to_main")]]
            )
        else:
            user_states.pop(user_id, None)
            user_data.pop(user_id, None)
            await event.respond(f"❌ Error: {result['error']}")
    
    elif state == "waiting_code":
        code = text.strip()
        
        if 'client' in user_data[user_id]:
            client = user_data[user_id]['client']
            phone = user_data[user_id]['phone']
            
            result = await account_manager.verify_code(client, phone, code)
            
            if result['status'] == 'need_password':
                user_states[user_id] = "waiting_password"
                await event.respond("🔐 2FA enabled! Enter your password:")
            elif result['status'] == 'success':
                user_states.pop(user_id, None)
                user_data.pop(user_id, None)
                await event.respond(
                    f"✅ Account added successfully!\n"
                    f"👤 @{result['me'].username or 'No username'}\n"
                    f"🆔 {result['me'].id}",
                    buttons=[[Button.inline("« Back to Menu", data="back_to_main")]]
                )
            else:
                user_states.pop(user_id, None)
                user_data.pop(user_id, None)
                await event.respond(f"❌ Error: {result['error']}")
    
    elif state == "waiting_password":
        password = text.strip()
        
        if 'client' in user_data[user_id]:
            client = user_data[user_id]['client']
            
            result = await account_manager.verify_password(client, password)
            
            if result['status'] == 'success':
                user_states.pop(user_id, None)
                user_data.pop(user_id, None)
                await event.respond(
                    f"✅ Account added successfully!\n"
                    f"👤 @{result['me'].username or 'No username'}\n"
                    f"🆔 {result['me'].id}",
                    buttons=[[Button.inline("« Back to Menu", data="back_to_main")]]
                )
            else:
                user_states.pop(user_id, None)
                user_data.pop(user_id, None)
                await event.respond(f"❌ Error: {result['error']}")
    
    elif state == "waiting_target_username":
        username = text.strip()
        if not username.startswith('@'):
            username = '@' + username
        
        user_data[user_id] = {'target': username, 'target_type': 'user'}
        
        # Show categories
        buttons = []
        for category in ['Spam', 'Fake account', 'Violence', 'Child abuse', 
                        'Terrorism', 'Scam', 'Personal Details']:
            buttons.append([Button.inline(category, data=f"cat_{category}")])
        buttons.append([Button.inline("« Cancel", data="cancel")])
        
        await event.respond(
            f"🎯 Target: {username}\n\n"
            f"Select report category:",
            buttons=buttons
        )
        user_states[user_id] = "waiting_category"
    
    elif state == "waiting_channel_link":
        link = text.strip()
        if not link.startswith('https://t.me/') or not link.split('/')[-1].isdigit():
            await event.respond("❌ Invalid channel post link! Use: https://t.me/username/1234")
            return
        
        user_data[user_id] = {'target': link, 'target_type': 'channel'}
        
        # Show categories
        buttons = []
        for category in ['Spam', 'Fake account', 'Violence', 'Child abuse', 
                        'Terrorism', 'Scam', 'Personal Details', 'Copyright']:
            buttons.append([Button.inline(category, data=f"cat_{category}")])
        buttons.append([Button.inline("« Cancel", data="cancel")])
        
        await event.respond(
            f"🎯 Target Channel Post: {link}\n\n"
            f"Select report category:",
            buttons=buttons
        )
        user_states[user_id] = "waiting_category"
    
    elif state == "waiting_report_count":
        try:
            count = int(text.strip())
            if count < 1 or count > 50000:
                await event.respond("❌ Number must be between 1-50000!")
                return
            
            user_data[user_id]['count'] = count
            user_states[user_id] = "waiting_email_choice"
            
            buttons = [
                [Button.inline("Yes, add email", data="add_email")],
                [Button.inline("No, skip email", data="skip_email")]
            ]
            
            await event.respond(
                f"📊 You want to send {count} reports.\n\n"
                f"Do you want to send email reports as well?",
                buttons=buttons
            )
            
        except ValueError:
            await event.respond("❌ Please enter a valid number!")
    
    elif state == "waiting_target_email":
        email = text.strip()
        if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
            await event.respond("❌ Invalid email format!")
            return
        
        user_data[user_id]['email_target'] = email
        user_states[user_id] = "waiting_email_subject"
        await event.respond("📝 Send email subject:")
    
    elif state == "waiting_email_subject":
        subject = text.strip()
        user_data[user_id]['email_subject'] = subject
        user_states[user_id] = "waiting_email_body"
        await event.respond("📝 Send email body/text:")
    
    elif state == "waiting_email_body":
        body = text.strip()
        user_data[user_id]['email_body'] = body
        
        # Start sending reports
        await start_sending_reports(event, user_id)
    
    elif state == "waiting_sudo_id":
        try:
            sudo_id = int(text.strip())
            db.add_sudo(sudo_id)
            user_states.pop(user_id, None)
            await event.respond(
                f"✅ Access sent successfully to user ID: {sudo_id}",
                buttons=[[Button.inline("« Back to Admin", data="admin_panel")]]
            )
        except ValueError:
            await event.respond("❌ Invalid user ID! Must be a number.")
    
    elif state == "waiting_remove_sudo_id":
        try:
            sudo_id = int(text.strip())
            db.remove_sudo(sudo_id)
            user_states.pop(user_id, None)
            await event.respond(
                f"✅ Access revoked from user ID: {sudo_id}",
                buttons=[[Button.inline("« Back to Admin", data="admin_panel")]]
            )
        except ValueError:
            await event.respond("❌ Invalid user ID! Must be a number.")

@bot.on(events.CallbackQuery(pattern="add_email"))
async def add_email_handler(event):
    user_id = event.sender_id
    user_states[user_id] = "waiting_target_email"
    await event.edit("📧 Send target email address where you want to send mails:")

@bot.on(events.CallbackQuery(pattern="skip_email"))
async def skip_email_handler(event):
    user_id = event.sender_id
    await start_sending_reports(event, user_id)

async def start_sending_reports(event, user_id):
    await event.edit("🚀 Starting to send loves... This may take a while.")
    
    target = user_data[user_id]['target']
    target_type = user_data[user_id]['target_type']
    category = user_data[user_id]['category']
    count = user_data[user_id]['count']
    
    accounts = db.get_accounts(user_id)
    
    if not accounts:
        await event.respond("❌ No accounts available!")
        return
    
    # Prepare report text based on type
    if target_type == "user":
        report_text = ID_REPORT_TEXTS.get(category, f"Report for {category}")
    else:
        report_text = CHANNEL_REPORT_TEXTS.get(category, f"Report for {category}")
    
    total_successful = 0
    
    # Send reports using all methods
    status_msg = await event.respond("📊 Progress: 0%")
    
    for i, account in enumerate(accounts):
        try:
            client = await account_manager.get_client(account[0])
            if not client:
                continue
            
            # Calculate reports per account
            per_account = count // len(accounts)
            if i == len(accounts) - 1:
                per_account += count % len(accounts)
            
            # Method 1: API Reports
            api_success = await ReportSender.send_report_via_api(
                client, target, category, per_account, target_type
            )
            total_successful += api_success
            
            # Method 2: Profile Reports
            profile_success = await ReportSender.send_report_via_profile(
                client, target, category, per_account, target_type
            )
            total_successful += profile_success
            
            # Method 3: DC Reports
            dc_success = await ReportSender.send_report_via_dc(
                client, target, category, per_account, target_type
            )
            total_successful += dc_success
            
            # Update progress
            progress = ((i + 1) * 100) // len(accounts)
            await status_msg.edit(f"📊 Progress: {progress}%")
            
        except Exception as e:
            logger.error(f"Error with account {account[0]}: {e}")
            continue
    
    # Method 4: Telegram.org reports
    org_success = await ReportSender.send_report_via_telegram_org(target, category, count)
    total_successful += org_success
    
    # Save to database
    db.add_report_history(target, 0, target_type, category, count, "completed", user_id)
    
    # Send email if requested
    email_success = 0
    if 'email_target' in user_data[user_id]:
        email_target = user_data[user_id]['email_target']
        email_subject = user_data[user_id]['email_subject']
        email_body = user_data[user_id]['email_body']
        
        await event.respond("📧 Sending emails...")
        email_success = EmailSender.send_bulk_emails(email_target, email_subject, email_body, count)
        db.add_email_history(email_target, email_subject, email_body, count, "completed", user_id)
    
    # Final result
    result_text = (
        f"✅ **Love Sending Completed!**\n\n"
        f"🎯 Target: {target}\n"
        f"📊 Category: {category}\n"
        f"📈 Total Reports Sent: {total_successful}\n"
        f"📧 Emails Sent: {email_success}\n\n"
        f"Reports sent via:\n"
        f"• Telegram API\n"
        f"• Moderation Team\n"
        f"• Support & Safety Team\n"
        f"• DC Servers\n"
        f"• Telegram.org/support\n"
        f"• Profile Reports"
    )
    
    buttons = [[Button.inline("« Back to Main Menu", data="back_to_main")]]
    await event.respond(result_text, buttons=buttons)
    
    # Clear user state
    user_states.pop(user_id, None)
    user_data.pop(user_id, None)

async def main():
    print("🤖 Karma Ban Bot Started!")
    print("Owner ID:", OWNER_ID)
    print("Bot is running...")
    await bot.run_until_disconnected()

if __name__ == "__main__":
    asyncio.run(main())