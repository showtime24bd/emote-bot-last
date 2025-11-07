import requests, os, psutil, sys, jwt, pickle, json, binascii, time, urllib3, base64, datetime, re, socket, threading, ssl, pytz, aiohttp, asyncio, random

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from protobuf_decoder.protobuf_decoder import Parser
from network_utils import *
from datetime import datetime
from google.protobuf.timestamp_pb2 import Timestamp
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from concurrent.futures import ThreadPoolExecutor
from threading import Thread

# Protocol Buffer Imports - Generated from proto/ directory definitions
from generated_proto import (
    DEcwHisPErMsG_pb2 as
    DecodeWhisperMsg,  # From: proto/DecodeWhisperMsg.proto
    MajoRLoGinrEs_pb2 as MajorLoginResponse,  # From: proto/MajorLoginRes.proto
    PorTs_pb2 as GetLoginDataResponse,  # From: proto/GetLoginDataRes.proto
    MajoRLoGinrEq_pb2 as MajorLoginRequest,  # From: proto/MajorLoginReq.proto
    sQ_pb2 as ReceivedChat,  # From: proto/recieved_chat.proto
)
from cfonts import render, say

# Import like utilities for player search and like functionality
from like_utils import search_player, send_like_to_player, get_like_count

# Import like bot accounts from separate configuration file
from like_bot_accounts import LIKE_BOT_ACCOUNTS

# Import player utilities for player info and API functions
from player_utils import get_player_info, get_player_name, get_api_token

# Import emote shortcuts from separate configuration file
from emote_shortcuts import SHORTCUT_EMOTES, DEFAULT_PLAYER_UIDS

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Core session management variables
session_writer = None
chat_handler = None
room_monitor = False
monitor_user = None
active_chat_id = None
target_user = None
surveillance = False
session_exit = False

# ═══════════════════════════════════════════════════════════════════════════════
# 🔐 MAIN BOT CREDENTIALS - এখানে আপনার credentials দিন
# ═══════════════════════════════════════════════════════════════════════════════

# Option 1: সরাসরি এখানে credentials দিন (সবচেয়ে সহজ!)
# এখানে আপনার Bot UID এবং Password দিন:
HARDCODED_BOT_UID = ""              # আপনার Bot UID এখানে
HARDCODED_BOT_PASSWORD = ""         # আপনার Bot Password এখানে

# উদাহরণ (Example):
# HARDCODED_BOT_UID = "4245749321"
# HARDCODED_BOT_PASSWORD = "71496B76FB9E4BA2C14F80D7A75A5DD25F75793F267E4C21B73D662881404ED1"

# Option 2: Environment Variable থেকে load করুন (.env file)
# উপরে কিছু না দিলে, .env file থেকে পড়বে

# Auto-select: Hardcoded থাকলে সেটা use করবে, না থাকলে .env থেকে পড়বে
MAIN_BOT_ACCOUNT = (
    HARDCODED_BOT_UID if HARDCODED_BOT_UID else os.getenv("MAIN_BOT_UID", "4245009683"),
    HARDCODED_BOT_PASSWORD if HARDCODED_BOT_PASSWORD else os.getenv("MAIN_BOT_PASSWORD", "15C7F23E9A6CA4A64D64AC519C33B85FB70B39DF42D931914B1F422A5EAA4BA8")
)

# ⚠️ WARNING: সরাসরি credentials দিলে GitHub-এ upload করার আগে remove করবেন!
# ═══════════════════════════════════════════════════════════════════════════════

# Bot credentials (set during initialization)
bot_uid_global = None
bot_password_global = None

request_config = {
    "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 11; ASUS_Z01QD Build/PI)",
    "Connection": "Keep-Alive",
    "Accept-Encoding": "gzip",
    "Content-Type": "application/x-www-form-urlencoded",
    "Expect": "100-continue",
    "X-Unity-Version": "2018.4.11f1",
    "X-GA": "v1 1",
    "ReleaseVersion": "OB51",
}

# Track running tasks to allow concurrent command execution
running_tasks = set()


def generate_color_variant():
    colors = [
        "[FF0000]", "[00FF00]", "[0000FF]", "[FFFF00]", "[FF00FF]", "[00FFFF]",
        "[FFFFFF]", "[FFA500]", "[A52A2A]", "[800080]", "[000000]", "[808080]",
        "[C0C0C0]", "[FFC0CB]", "[FFD700]", "[ADD8E6]", "[90EE90]", "[D2691E]",
        "[DC143C]", "[00CED1]", "[9400D3]", "[F08080]", "[20B2AA]", "[FF1493]",
        "[7CFC00]", "[B22222]", "[FF4500]", "[DAA520]", "[00BFFF]", "[00FF7F]",
        "[4682B4]", "[6495ED]", "[5F9EA0]", "[DDA0DD]", "[E6E6FA]", "[B0C4DE]",
        "[556B2F]", "[8FBC8F]", "[2E8B57]", "[3CB371]", "[6B8E23]", "[808000]",
        "[B8860B]", "[CD5C5C]", "[8B0000]", "[FF6347]", "[FF8C00]", "[BDB76B]",
        "[9932CC]", "[8A2BE2]", "[4B0082]", "[6A5ACD]", "[7B68EE]", "[4169E1]",
        "[1E90FF]", "[191970]", "[00008B]", "[000080]", "[008080]", "[008B8B]"
    ]
    import random
    return random.choice(colors)


async def secure_data_encoder(encoded_data):
    key = b"Yg&tc%DEuh6%Zc^8"
    iv = b"6oyZDr22E3ychjM%"
    cipher = AES.new(key, AES.MODE_CBC, iv)
    padded_message = pad(encoded_data, AES.block_size)
    encrypted_payload = cipher.encrypt(padded_message)
    return encrypted_payload


async def authenticate_user_credentials(user_id, pass_key):
    url = "https://100067.connect.garena.com/oauth/guest/token/grant"
    headers = {
        "Host": "100067.connect.garena.com",
        "User-Agent": (await Ua()),
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "close",
    }
    data = {
        "uid": user_id,
        "password": pass_key,
        "response_type": "token",
        "client_type": "2",
        "client_secret":
        "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3",
        "client_id": "100067",
    }
    async with aiohttp.ClientSession() as session:
        async with session.post(url, headers=request_config,
                                data=data) as response:
            if response.status != 200:
                return "Failed to get access token"
            data = await response.json()
            open_id = data.get("open_id")
            access_token = data.get("access_token")
            return (open_id,
                    access_token) if open_id and access_token else (None, None)


async def prepare_authentication_payload(session_id, auth_token):
    major_login = MajorLoginRequest.MajorLogin()
    major_login.event_time = str(datetime.now())[:-7]
    major_login.game_name = "free fire"
    major_login.platform_id = 1
    major_login.client_version = "1.118.1"
    major_login.system_software = "Android OS 9 / API-28 (PQ3B.190801.10101846/G9650ZHU2ARC6)"
    major_login.system_hardware = "Handheld"
    major_login.telecom_operator = "Verizon"
    major_login.network_type = "WIFI"
    major_login.screen_width = 1920
    major_login.screen_height = 1080
    major_login.screen_dpi = "280"
    major_login.processor_details = "ARM64 FP ASIMD AES VMH | 2865 | 4"
    major_login.memory = 3003
    major_login.gpu_renderer = "Adreno (TM) 640"
    major_login.gpu_version = "OpenGL ES 3.1 v1.46"
    major_login.unique_device_id = "Google|34a7dcdf-a7d5-4cb6-8d7e-3b0e448a0c57"
    major_login.client_ip = "223.191.51.89"
    major_login.language = "en"
    major_login.open_id = session_id
    major_login.open_id_type = "4"
    major_login.device_type = "Handheld"
    memory_available = major_login.memory_available
    memory_available.version = 55
    memory_available.hidden_value = 81
    major_login.access_token = auth_token
    major_login.platform_sdk_id = 1
    major_login.network_operator_a = "Verizon"
    major_login.network_type_a = "WIFI"
    major_login.client_using_version = "7428b253defc164018c604a1ebbfebdf"
    major_login.external_storage_total = 36235
    major_login.external_storage_available = 31335
    major_login.internal_storage_total = 2519
    major_login.internal_storage_available = 703
    major_login.game_disk_storage_available = 25010
    major_login.game_disk_storage_total = 26628
    major_login.external_sdcard_avail_storage = 32992
    major_login.external_sdcard_total_storage = 36235
    major_login.login_by = 3
    major_login.library_path = "/data/app/com.dts.freefireth-YPKM8jHEwAJlhpmhDhv5MQ==/lib/arm64"
    major_login.reg_avatar = 1
    major_login.library_token = "5b892aaabd688e571f688053118a162b|/data/app/com.dts.freefireth-YPKM8jHEwAJlhpmhDhv5MQ==/base.apk"
    major_login.channel_type = 3
    major_login.cpu_type = 2
    major_login.cpu_architecture = "64"
    major_login.client_version_code = "2019119030"
    major_login.graphics_api = "OpenGLES2"
    major_login.supported_astc_bitset = 16383
    major_login.login_open_id_type = 4
    major_login.analytics_detail = b"FwQVTgUPX1UaUllDDwcWCRBpWA0OUgsvA1snWlBaO1kFYg=="
    major_login.loading_time = 13564
    major_login.release_channel = "android"
    major_login.extra_info = "KqsHTymw5/5GB23YGniUYN2/q47GATrq7eFeRatf0NkwLKEMQ0PK5BKEk72dPflAxUlEBir6Vtey83XqF593qsl8hwY="
    major_login.android_engine_init_flag = 110009
    major_login.if_push = 1
    major_login.is_vpn = 1
    major_login.origin_platform_type = "4"
    major_login.primary_platform_type = "4"
    serialized_data = major_login.SerializeToString()
    return await secure_data_encoder(serialized_data)


async def submit_authentication_request(auth_payload):
    url = "https://loginbp.ggblueshark.com/MajorLogin"
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE
    async with aiohttp.ClientSession() as session:
        async with session.post(url,
                                data=auth_payload,
                                headers=request_config,
                                ssl=ssl_context) as response:
            if response.status == 200:
                return await response.read()
            return None


async def retrieve_session_configuration(base_url, auth_data, session_token):
    url = f"https://clientbp.ggblueshark.com/GetLoginData"
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE
    request_config["Authorization"] = f"Bearer {session_token}"
    async with aiohttp.ClientSession() as session:
        async with session.post(url,
                                data=auth_data,
                                headers=request_config,
                                ssl=ssl_context) as response:
            if response.status == 200:
                return await response.read()
            return None


async def parse_authentication_response(auth_response):
    proto = MajorLoginResponse.MajorLoginRes()
    proto.ParseFromString(auth_response)
    return proto


async def decode_session_data(session_data):
    proto = GetLoginDataResponse.GetLoginData()
    proto.ParseFromString(session_data)
    return proto


async def DecodeWhisperMessage(hex_packet):
    packet = bytes.fromhex(hex_packet)
    proto = DecodeWhisperMsg.DecodeWhisper()
    proto.ParseFromString(packet)
    return proto


async def decode_team_packet(hex_packet):
    packet = bytes.fromhex(hex_packet)
    proto = ReceivedChat.recieved_chat()
    proto.ParseFromString(packet)
    return proto


async def xAuThSTarTuP(TarGeT, token, timestamp, key, iv):
    uid_hex = hex(TarGeT)[2:]
    uid_length = len(uid_hex)
    encrypted_timestamp = await DecodE_HeX(timestamp)
    encrypted_account_token = token.encode().hex()
    encrypted_packet = await EnC_PacKeT(encrypted_account_token, key, iv)
    encrypted_packet_length = hex(len(encrypted_packet) // 2)[2:]
    if uid_length == 9:
        headers = "0000000"
    elif uid_length == 8:
        headers = "00000000"
    elif uid_length == 10:
        headers = "000000"
    elif uid_length == 7:
        headers = "000000000"
    else:
        print(
            "[SYSTEM] Warning: Detected unexpected user identifier length - applying standard formatting protocol"
        )
        headers = "0000000"
    return f"0115{headers}{uid_hex}{encrypted_timestamp}00000{encrypted_packet_length}{encrypted_packet}"


async def cHTypE(H):
    if not H:
        return "Squid"
    elif H == 1:
        return "Clan"
    elif H == 2:
        return "Private"


async def SEndMsG(H, message, Uid, chat_id, key, iv):
    TypE = await cHTypE(H)
    if TypE == "Squid":
        msg_packet = await xSEndMsgsQ(message, chat_id, key, iv)
    elif TypE == "Clan":
        msg_packet = await xSEndMsg(message, 1, chat_id, chat_id, key, iv)
    elif TypE == "Private":
        msg_packet = await xSEndMsg(message, 2, Uid, Uid, key, iv)
    return msg_packet


async def transmit_network_packet(OnLinE, ChaT, TypE, PacKeT):
    if TypE == "Chat" and ChaT:
        chat_handler.write(PacKeT)
        await chat_handler.drain()
    elif TypE == "Online":
        retry_count = 0
        max_retries = 15
        while retry_count < max_retries:
            if session_writer is not None:
                try:
                    session_writer.write(PacKeT)
                    await session_writer.drain()
                    return
                except Exception as e:
                    print(
                        f"[NETWORK] Error writing to session_writer: {e}, retrying..."
                    )
            await asyncio.sleep(0.2)
            retry_count += 1
        print(
            "[NETWORK] Failed to send packet - session_writer not available after retries"
        )
    else:
        return "Unsupported Type! >> Error"


async def establish_real_time_connection(ip,
                                         port,
                                         key,
                                         iv,
                                         AutHToKen,
                                         reconnect_delay=0.5):
    global session_writer, room_monitor, chat_handler, monitor_user, active_chat_id, target_user, session_type, current_user, surveillance, network_data, session_exit
    while True:
        try:
            reader, writer = await asyncio.open_connection(ip, int(port))
            session_writer = writer
            bytes_payload = bytes.fromhex(AutHToKen)
            session_writer.write(bytes_payload)
            await session_writer.drain()
            print(
                f"[ONLINE] Online connection established successfully to {ip}:{port}"
            )
            while True:
                network_data = await reader.read(9999)
                if not network_data:
                    break

                if network_data.hex().startswith("0500") and len(
                        network_data.hex()) > 1000:
                    try:
                        print(
                            "[NETWORK] Successfully received encrypted data transmission from server endpoint"
                        )
                        packet = await DeCode_PackEt(network_data.hex()[10:])
                        print(
                            "[CRYPTO] Data packet decryption completed successfully"
                        )
                        packet = json.loads(packet)
                        OwNer_UiD, CHaT_CoDe, SQuAD_CoDe = await GeTSQDaTa(
                            packet)

                        JoinCHaT = await AutH_Chat(3, OwNer_UiD, CHaT_CoDe,
                                                   key, iv)
                        await transmit_network_packet(chat_handler,
                                                      session_writer, "Chat",
                                                      JoinCHaT)

                        color1 = generate_color_variant()
                        color2 = generate_color_variant()
                        dev = xMsGFixinG("DELTA")
                        like_bots = len(LIKE_BOT_ACCOUNTS)
                        message = "[B][C]{}\n- Welcome To DELTA EMOTE & LIKE BOT! \n\n{}- Quick Emotes: /m18 /p /c /gf /g\n- More: /m10 /flag /car /bike /hart\n- Auto Emote: /ak\n- Like: /like {}\n- Search: /search {}\n\n[00FF00]Like Bots: {}\n[00FF00]Dev: @{}".format(
                            color1, color2, xMsGFixinG("uid"),
                            xMsGFixinG("uid"), like_bots, dev)
                        P = await SEndMsG(0, message, OwNer_UiD, OwNer_UiD,
                                          key, iv)
                        await transmit_network_packet(chat_handler,
                                                      session_writer, "Chat",
                                                      P)

                    except:
                        if network_data.hex().startswith("0500") and len(
                                network_data.hex()) > 1000:
                            try:
                                print(
                                    "[NETWORK] Processing encrypted data transmission - retry sequence initiated"
                                )
                                packet = await DeCode_PackEt(
                                    network_data.hex()[10:])
                                print(
                                    "[CRYPTO] Data packet decryption completed successfully during retry sequence"
                                )
                                packet = json.loads(packet)
                                OwNer_UiD, CHaT_CoDe, SQuAD_CoDe = await GeTSQDaTa(
                                    packet)

                                JoinCHaT = await AutH_Chat(
                                    3, OwNer_UiD, CHaT_CoDe, key, iv)
                                await transmit_network_packet(
                                    chat_handler, session_writer, "Chat",
                                    JoinCHaT)

                                color1 = generate_color_variant()
                                color2 = generate_color_variant()
                                cmd1 = xMsGFixinG("123456789")
                                cmd2 = xMsGFixinG("909042007")
                                dev = xMsGFixinG("Delta Rage Exe")
                                like_bots = len(LIKE_BOT_ACCOUNTS)
                                message = "[B][C]{}\n- Welcome To DELTA RAGE EXE Emote Bot! \n\n{}- Commands: @a {} {}\n\n[00FF00]Like Bots Active: {}\n[00FF00]Dev: @{}".format(
                                    color1, color2, cmd1, cmd2, like_bots, dev)
                                P = await SEndMsG(0, message, OwNer_UiD,
                                                  OwNer_UiD, key, iv)
                                await transmit_network_packet(
                                    chat_handler, session_writer, "Chat", P)
                            except:
                                pass

            session_writer.close()
            await session_writer.wait_closed()
            session_writer = None

        except Exception as e:
            print(
                f"[NETWORK] Connection termination detected at endpoint {ip}:{port} - Error: {e}"
            )
            session_writer = None
        await asyncio.sleep(reconnect_delay)


async def establish_chat_connection(ip,
                                    port,
                                    AutHToKen,
                                    key,
                                    iv,
                                    LoGinDaTaUncRypTinG,
                                    ready_event,
                                    reconnect_delay=0.5):
    global room_monitor, chat_handler, monitor_user, active_chat_id, target_user, session_writer, chat_id, XX, uid, surveillance, network_data, session_exit
    while True:
        try:
            reader, writer = await asyncio.open_connection(ip, int(port))
            chat_handler = writer
            bytes_payload = bytes.fromhex(AutHToKen)
            chat_handler.write(bytes_payload)
            await chat_handler.drain()
            ready_event.set()
            if LoGinDaTaUncRypTinG.Clan_ID:
                clan_id = LoGinDaTaUncRypTinG.Clan_ID
                clan_compiled_data = LoGinDaTaUncRypTinG.Clan_Compiled_Data
                print(
                    "\n[COMMUNITY] Bot has successfully established connection to clan communication system"
                )
                print(f"[COMMUNITY] Connected to clan identifier: {clan_id}")
                print(
                    "[COMMUNITY] Clan communication channel initialized and operational"
                )
                pK = await AuthClan(clan_id, clan_compiled_data, key, iv)
                if chat_handler:
                    chat_handler.write(pK)
                    await chat_handler.drain()
            while True:
                data = await reader.read(9999)
                if not data:
                    break

                if data.hex().startswith("120000"):
                    msg = await DeCode_PackEt(data.hex()[10:])
                    chatdata = json.loads(msg)
                    try:
                        response = await DecodeWhisperMessage(data.hex()[10:])
                        uid = response.Data.uid
                        chat_id = response.Data.Chat_ID
                        XX = response.Data.chat_type
                        inPuTMsG = response.Data.msg.lower()
                    except:
                        response = None

                    if response:
                        # ===== Public Access - All Commands Available to Everyone =====
                        # No authorization required - commands work from anywhere (DM, Squad, Clan/Guild)
                        sender_uid = str(uid)
                        print(
                            f"[COMMAND] Processing command from UID: {sender_uid}"
                        )

                        if inPuTMsG.startswith("/5"):
                            # Capture variables before creating background task
                            chat_type_captured = response.Data.chat_type
                            uid_captured = uid
                            chat_id_captured = chat_id
                            key_captured = key
                            iv_captured = iv

                            # Create background task for squad invite
                            # This allows other commands to run concurrently
                            async def send_invite_background():
                                try:
                                    print(
                                        "[MESSAGING] Executing /5 invite command"
                                    )

                                    # Send initial message
                                    message = "[B][C]{}\n\n✅ Sending invite...\nAccept Fast!\n\n".format(
                                        generate_color_variant())
                                    P = await SEndMsG(chat_type_captured,
                                                      message, uid_captured,
                                                      chat_id_captured,
                                                      key_captured,
                                                      iv_captured)
                                    await transmit_network_packet(
                                        chat_handler, session_writer, "Chat",
                                        P)

                                    # Wait a bit for message to send
                                    await asyncio.sleep(0.5)

                                    # Open squad
                                    PAc = await OpEnSq(key_captured,
                                                       iv_captured, "default")
                                    await transmit_network_packet(
                                        chat_handler, session_writer, "Online",
                                        PAc)
                                    await asyncio.sleep(0.5)

                                    # Change squad settings
                                    C = await cHSq(5, uid_captured,
                                                   key_captured, iv_captured,
                                                   "default")
                                    await transmit_network_packet(
                                        chat_handler, session_writer, "Online",
                                        C)
                                    await asyncio.sleep(0.5)

                                    # Send invitation
                                    V = await SEnd_InV(5, uid_captured,
                                                       key_captured,
                                                       iv_captured, "default")
                                    await transmit_network_packet(
                                        chat_handler, session_writer, "Online",
                                        V)
                                    await asyncio.sleep(0.5)

                                    # Exit squad after sending invite
                                    E = await ExiT(None, key_captured,
                                                   iv_captured)
                                    await asyncio.sleep(1)
                                    await transmit_network_packet(
                                        chat_handler, session_writer, "Online",
                                        E)

                                    # Send success message
                                    success_msg = "[B][C]{}\n\n✅ Invite sent!\nCheck your invitations\n\n".format(
                                        generate_color_variant())
                                    P2 = await SEndMsG(chat_type_captured,
                                                       success_msg,
                                                       uid_captured,
                                                       chat_id_captured,
                                                       key_captured,
                                                       iv_captured)
                                    await transmit_network_packet(
                                        chat_handler, session_writer, "Chat",
                                        P2)

                                    print(
                                        "[MESSAGING] /5 invite sent successfully"
                                    )

                                except Exception as e:
                                    print(
                                        f"[MESSAGING] Error in /5 command: {e}"
                                    )
                                    import traceback
                                    traceback.print_exc()

                                    message = "[B][C]{}\n\n[FF0000]❌ Error sending invite!\n\n[FFFFFF]Please try again or contact admin".format(
                                        generate_color_variant())
                                    P = await SEndMsG(chat_type_captured,
                                                      message, uid_captured,
                                                      chat_id_captured,
                                                      key_captured,
                                                      iv_captured)
                                    await transmit_network_packet(
                                        chat_handler, session_writer, "Chat",
                                        P)

                            # Run in background - don't await!
                            task = asyncio.create_task(
                                send_invite_background())
                            running_tasks.add(task)
                            task.add_done_callback(running_tasks.discard)

                            print(
                                f"[INVITE] ⚡ Command started in background - other commands will work!"
                            )

                        if inPuTMsG.startswith("/"):
                            CodE = inPuTMsG.split("/")[1].strip()
                            try:
                                dd = chatdata["5"]["data"]["16"]
                                print(
                                    "[MESSAGING] Retrying private communication protocol execution"
                                )
                                EM = await GenJoinSquadsPacket(CodE, key, iv)
                                await transmit_network_packet(
                                    chat_handler, session_writer, "Online", EM)
                            except Exception as e:
                                print(
                                    "[MESSAGING] Retrying team-based communication request processing"
                                )

                        if inPuTMsG.startswith("leave"):
                            leave = await ExiT(uid, key, iv)
                            await transmit_network_packet(
                                chat_handler, session_writer, "Online", leave)

                        if inPuTMsG.strip().startswith("/s"):
                            EM = await FS(key, iv)
                            await transmit_network_packet(
                                chat_handler, session_writer, "Online", EM)

                        if inPuTMsG.strip().startswith("/start"):
                            try:
                                dd = chatdata["5"]["data"]["16"]
                                print(
                                    "[MESSAGING] Executing secondary private communication protocol retry sequence"
                                )
                                message = "[B][C]{}\n\nOnly In Squad!\n\n".format(
                                    generate_color_variant())
                                P = await SEndMsG(response.Data.chat_type,
                                                  message, uid, chat_id, key,
                                                  iv)
                                await transmit_network_packet(
                                    chat_handler, session_writer, "Chat", P)
                            except:
                                print(
                                    "[MESSAGING] Executing secondary team-based communication processing sequence"
                                )
                                parts = inPuTMsG.strip().split()
                                print(
                                    f"[MESSAGING] Communication session details - Type: {response.Data.chat_type}, User ID: {uid}, Session ID: {chat_id}"
                                )
                                message = "[B][C]{}\nEmote Activate -> {}\n".format(
                                    generate_color_variant(), xMsGFixinG(uid))

                                P = await SEndMsG(response.Data.chat_type,
                                                  message, uid, chat_id, key,
                                                  iv)

                                uid2 = uid3 = uid4 = uid5 = None
                                s = False

                                try:
                                    uid = int(parts[1])
                                    uid2 = int(parts[2])
                                    uid3 = int(parts[3])
                                    uid4 = int(parts[4])
                                    uid5 = int(parts[5])
                                    idT = int(parts[5])
                                except ValueError as ve:
                                    print(
                                        f"[SYSTEM] Command parsing error detected - ValueError: {ve}"
                                    )
                                    s = True
                                except Exception:
                                    idT = len(parts) - 1
                                    idT = int(parts[idT])
                                    print(
                                        f"[SYSTEM] Target identifier assigned: {idT}"
                                    )
                                    print(
                                        f"[SYSTEM] User identifier detected: {uid}"
                                    )

                                if not s:
                                    try:
                                        await transmit_network_packet(
                                            chat_handler, session_writer,
                                            "Chat", P)

                                        H = await Emote_k(uid, idT, key, iv)
                                        await transmit_network_packet(
                                            chat_handler, session_writer,
                                            "Online", H)

                                        if uid2:
                                            H = await Emote_k(
                                                uid2, idT, key, iv)
                                            await transmit_network_packet(
                                                chat_handler, session_writer,
                                                "Online", H)
                                        if uid3:
                                            H = await Emote_k(
                                                uid3, idT, key, iv)
                                            await transmit_network_packet(
                                                chat_handler, session_writer,
                                                "Online", H)
                                        if uid4:
                                            H = await Emote_k(
                                                uid4, idT, key, iv)
                                            await transmit_network_packet(
                                                chat_handler, session_writer,
                                                "Online", H)
                                        if uid5:
                                            H = await Emote_k(
                                                uid5, idT, key, iv)
                                            await transmit_network_packet(
                                                chat_handler, session_writer,
                                                "Online", H)
                                    except Exception as e:
                                        pass

                        # ===== Help Command - Shows all available commands =====
                        if inPuTMsG.startswith("/help") or inPuTMsG.startswith(
                                "/commands") or inPuTMsG.startswith("/cmd"):
                            uid = response.Data.uid
                            chat_id = response.Data.Chat_ID

                            # Send help in multiple parts to avoid truncation
                            help_part1 = f"""[B][C]{generate_color_variant()}
[FFFF00]╔═══ BOT COMMANDS ═══╗[FFFFFF]

[00FFFF]💖 LIKE COMMANDS:[FFFFFF]
/like <uid> [region]
/likecount <uid> [region]
/search <uid> [region]

[FF00FF]👥 SQUAD COMMANDS:[FFFFFF]
/5 - Accept invite
/join <code>
leave - Exit squad

[FFFFFF]More commands -> /help2"""

                            help_part2 = f"""[B][C]{generate_color_variant()}
[FFFF00]╔═══ BOT COMMANDS ═══╗[FFFFFF]

[00FF00]🎭 EMOTE COMMANDS:[FFFFFF]
@a <uid> <emote_id> [region]
@emote <uid1-5> <emote_id>
/ak - Auto emote

[FF8800]📊 INFO COMMANDS:[FFFFFF]
@info <uid>
/status - Bot stats
/about - Bot info

[FFFFFF]Quick emotes -> /help3"""

                            help_part3 = f"""[B][C]{generate_color_variant()}
[FFFF00]╔═══ QUICK EMOTES ═══╗[FFFFFF]

/m18 /p /c /gf /g /m10
/flag /car /bike /par
/fam /mp4 /xm8 /hart

[00FFFF]Regions:[FFFFFF] SG,IND,BD,BR
PK,US,ID,TH,VN,MY

[FFFF00]Discord:[FFFFFF] @dre.jihad"""

                            # Send all parts
                            P1 = await SEndMsG(response.Data.chat_type,
                                               help_part1, uid, chat_id, key,
                                               iv)
                            await transmit_network_packet(
                                chat_handler, session_writer, "Chat", P1)
                            await asyncio.sleep(0.5)

                            P2 = await SEndMsG(response.Data.chat_type,
                                               help_part2, uid, chat_id, key,
                                               iv)
                            await transmit_network_packet(
                                chat_handler, session_writer, "Chat", P2)
                            await asyncio.sleep(0.5)

                            P3 = await SEndMsG(response.Data.chat_type,
                                               help_part3, uid, chat_id, key,
                                               iv)
                            await transmit_network_packet(
                                chat_handler, session_writer, "Chat", P3)

                            print(
                                f"[HELP] All help messages sent to UID: {uid}")

                        # ===== Help Part 2 & 3 Commands =====
                        if inPuTMsG.startswith("/help2"):
                            uid = response.Data.uid
                            chat_id = response.Data.Chat_ID

                            help_part2 = f"""[B][C]{generate_color_variant()}
[FFFF00]╔═══ BOT COMMANDS ═══╗[FFFFFF]

[00FF00]🎭 EMOTE COMMANDS:[FFFFFF]
@a <uid> <emote_id> [region]
@emote <uid1-5> <emote_id>
/ak - Auto emote

[FF8800]📊 INFO COMMANDS:[FFFFFF]
@info <uid>
/status - Bot stats
/about - Bot info

[FFFFFF]Quick emotes -> /help3"""

                            P = await SEndMsG(response.Data.chat_type,
                                              help_part2, uid, chat_id, key,
                                              iv)
                            await transmit_network_packet(
                                chat_handler, session_writer, "Chat", P)

                        if inPuTMsG.startswith("/help3"):
                            uid = response.Data.uid
                            chat_id = response.Data.Chat_ID

                            help_part3 = f"""[B][C]{generate_color_variant()}
[FFFF00]╔═══ QUICK EMOTES ═══╗[FFFFFF]

/m18 /p /c /gf /g /m10
/flag /car /bike /par
/fam /mp4 /xm8 /hart

[00FFFF]Regions:[FFFFFF] SG,IND,BD,BR
PK,US,ID,TH,VN,MY

[FFFF00]Discord:[FFFFFF] @dre.jihad"""

                            P = await SEndMsG(response.Data.chat_type,
                                              help_part3, uid, chat_id, key,
                                              iv)
                            await transmit_network_packet(
                                chat_handler, session_writer, "Chat", P)

                        # ===== Status Command - Shows bot statistics =====
                        if inPuTMsG.startswith(
                                "/status") or inPuTMsG.startswith(
                                    "/stats") or inPuTMsG.startswith("/info"):
                            uid = response.Data.uid
                            chat_id = response.Data.Chat_ID

                            total_accounts = len(LIKE_BOT_ACCOUNTS)
                            max_likes_per_command = 100

                            status_message = f"""[B][C]{generate_color_variant()}

╔══════════════════════════════╗
║   📊 [00FF00]BOT STATUS[FFFFFF]          ║
╚══════════════════════════════╝

[FFFF00]🤖 Bot Status:[FFFFFF] [00FF00]● ONLINE[FFFFFF]
[FFFF00]💖 Total Like Bots:[FFFFFF] {total_accounts}
[FFFF00]🎯 Likes Per Command:[FFFFFF] {max_likes_per_command}
[FFFF00]⚡ Background Tasks:[FFFFFF] Enabled
[FFFF00]🌍 Region Support:[FFFFFF] Multi-Region

[00FFFF]━━━ FEATURES ━━━[FFFFFF]
✅ Random Account Selection
✅ Concurrent Command Execution
✅ Multi-Region Support
✅ Auto Squad Invite
✅ Advanced Emote System
✅ Player Search & Info

[FF00FF]━━━━━━━━━━━━━━━━━━━━━━━━━━[FFFFFF]
[FFFF00]Developer:[FFFFFF] @dre.jihad
[00FF00]Type /help for commands![FFFFFF]"""

                            P = await SEndMsG(response.Data.chat_type,
                                              status_message, uid, chat_id,
                                              key, iv)
                            await transmit_network_packet(
                                chat_handler, session_writer, "Chat", P)
                            print(
                                f"[STATUS] Status command sent to UID: {uid}")

                        # ===== About Command - Shows bot information =====
                        if inPuTMsG.startswith(
                                "/about") or inPuTMsG.startswith("/version"):
                            uid = response.Data.uid
                            chat_id = response.Data.Chat_ID

                            about_message = f"""[B][C]{generate_color_variant()}

╔══════════════════════════════╗
║   🤖 [FFFF00]ABOUT THIS BOT[FFFFFF]    ║
╚══════════════════════════════╝

[00FFFF]━━━ BOT INFO ━━━[FFFFFF]
[FFFF00]Name:[FFFFFF] Delta Like Bot
[FFFF00]Version:[FFFFFF] 3.0 Advanced
[FFFF00]Type:[FFFFFF] Multi-Function Bot
[FFFF00]Language:[FFFFFF] Python Asyncio

[FF00FF]━━━ CAPABILITIES ━━━[FFFFFF]
💖 Send up to 100 random likes
🎭 Advanced emote system
👥 Auto squad management
📊 Player information lookup
🌍 Multi-region support
⚡ Background task processing

[00FF00]━━━ SUPPORT ━━━[FFFFFF]
[FFFF00]Discord:[FFFFFF] @dre.jihad
[FFFF00]Commands:[FFFFFF] Type /help

[FFFFFF]Made with [FF0000]❤[FFFFFF] for Free Fire Community"""

                            P = await SEndMsG(response.Data.chat_type,
                                              about_message, uid, chat_id, key,
                                              iv)
                            await transmit_network_packet(
                                chat_handler, session_writer, "Chat", P)
                            print(f"[ABOUT] About command sent to UID: {uid}")

                        if inPuTMsG in ("hi", "hello", "fen", "salam", "hey",
                                        "sup"):
                            uid = response.Data.uid
                            chat_id = response.Data.Chat_ID
                            message = f"[B][C]{generate_color_variant()}\n\n👋 Hello! I'm Delta Like Bot\n\n[00FF00]✅ Status: Online & Ready[FFFFFF]\n\n[FFFF00]📋 Quick Start:[FFFFFF]\n• Type [00FFFF]/help[FFFFFF] - See all commands\n• Type [00FFFF]/status[FFFFFF] - Check bot stats\n• Type [00FFFF]/about[FFFFFF] - About this bot\n\n[FF00FF]Discord:[FFFFFF] @dre.jihad"
                            P = await SEndMsG(response.Data.chat_type, message,
                                              uid, chat_id, key, iv)
                            await transmit_network_packet(
                                chat_handler, session_writer, "Chat", P)

                        # ===== Shortcut Commands for Quick Emotes =====
                        # Shortcuts are now loaded from emote_shortcuts.py
                        # Check if message starts with any shortcut command
                        parts = inPuTMsG.strip().split()
                        
                        # Check for multi-word commands like "/p secret" or "/p crazy"
                        command = parts[0] if parts else ""
                        uid_offset = 1  # Default offset for UID parsing
                        
                        if len(parts) >= 2 and f"{parts[0]} {parts[1]}" in SHORTCUT_EMOTES:
                            command = f"{parts[0]} {parts[1]}"
                            uid_offset = 2  # Skip command word + variant word
                        
                        if command in SHORTCUT_EMOTES:
                            emote_id, emote_name, default_target = SHORTCUT_EMOTES[command]

                            try:
                                # Parse custom UIDs from command if provided
                                # Custom UIDs সব emote commands এর জন্য কাজ করবে
                                custom_uids = []
                                if len(parts) > uid_offset:
                                    for uid_str in parts[uid_offset:]:
                                        try:
                                            custom_uids.append(int(uid_str))
                                        except ValueError:
                                            pass
                                
                                # Determine target UIDs based on priority:
                                # 1. Custom UIDs from command (সব emote commands এর জন্য)
                                # 2. Default target from shortcut config
                                # 3. DEFAULT_PLAYER_UIDS
                                if custom_uids:
                                    target_uids = custom_uids
                                    uid_type = "Custom"
                                elif default_target is not None:
                                    # Check if it's a single UID or list of UIDs
                                    if isinstance(default_target, list):
                                        target_uids = default_target
                                        uid_type = "Preset"
                                    else:
                                        target_uids = [default_target]
                                        uid_type = "Preset"
                                else:
                                    target_uids = DEFAULT_PLAYER_UIDS
                                    uid_type = "Default"
                                
                                targets_text = ", ".join([
                                    xMsGFixinG(str(p_uid))
                                    for p_uid in target_uids
                                ])
                                
                                success_msg = f'[B][C]{generate_color_variant()}\n\n✅ Sending {emote_name} Emote {xMsGFixinG(str(emote_id))}\n\n[FFFF00]{uid_type} Targets:[FFFFFF]\n{targets_text}\n'
                                P = await SEndMsG(response.Data.chat_type,
                                                  success_msg, uid, chat_id,
                                                  key, iv)
                                await transmit_network_packet(
                                    chat_handler, session_writer, "Chat", P)

                                for player_uid in target_uids:
                                    print(
                                        f"[EMOTE] Sending emote {emote_id} to player {player_uid}"
                                    )
                                    emote_packet = await Emote_k(
                                        player_uid, emote_id, key, iv,
                                        "default")
                                    await transmit_network_packet(
                                        chat_handler, session_writer, "Online",
                                        emote_packet)
                                    await asyncio.sleep(0.1)

                                final_msg = f'[B][C]{generate_color_variant()}\n\n✅ Emotes Sent Successfully!\n[00FF00]Total: {len(target_uids)} player(s)\n'
                                P = await SEndMsG(response.Data.chat_type,
                                                  final_msg, uid, chat_id, key,
                                                  iv)
                                await transmit_network_packet(
                                    chat_handler, session_writer, "Chat", P)

                            except Exception as e:
                                error_msg = f'[B][C]{generate_color_variant()}\n\n❌ Command Failed!\n\nError: {str(e)}\n'
                                P = await SEndMsG(response.Data.chat_type,
                                                  error_msg, uid, chat_id, key,
                                                  iv)
                                await transmit_network_packet(
                                    chat_handler, session_writer, "Chat", P)
                                print(f"[EMOTE] Shortcut {command} error: {e}")

                        # Enhanced /ak command with default values
                        if inPuTMsG.strip().startswith('/ak'):
                            parts = inPuTMsG.strip().split()

                            # If just "/ak" without arguments, use defaults
                            if len(parts) == 1:
                                player_uids = [2026869882, 2303950929]
                                emote_id = 909000063

                                targets_text = ", ".join([
                                    xMsGFixinG(str(p_uid))
                                    for p_uid in player_uids
                                ])
                                success_msg = f'[B][C]{generate_color_variant()}\n\n✅ Sending Default Emote {xMsGFixinG(str(emote_id))}\n\nTargets: {targets_text}\n'
                                P = await SEndMsG(response.Data.chat_type,
                                                  success_msg, uid, chat_id,
                                                  key, iv)
                                await transmit_network_packet(
                                    chat_handler, session_writer, "Chat", P)

                                try:
                                    for player_uid in player_uids:
                                        print(
                                            f"[EMOTE] Sending default emote {emote_id} to player {player_uid}"
                                        )
                                        emote_packet = await Emote_k(
                                            player_uid, emote_id, key, iv,
                                            "default")
                                        await transmit_network_packet(
                                            chat_handler, session_writer,
                                            "Online", emote_packet)
                                        await asyncio.sleep(0.1)

                                    final_msg = f'[B][C]{generate_color_variant()}\n\n✅ Emotes Sent Successfully!\n'
                                    P = await SEndMsG(response.Data.chat_type,
                                                      final_msg, uid, chat_id,
                                                      key, iv)
                                    await transmit_network_packet(
                                        chat_handler, session_writer, "Chat",
                                        P)
                                except Exception as e:
                                    error_msg = f'[B][C]{generate_color_variant()}\n\n❌ Command Failed!\n\nError: {str(e)}\n'
                                    P = await SEndMsG(response.Data.chat_type,
                                                      error_msg, uid, chat_id,
                                                      key, iv)
                                    await transmit_network_packet(
                                        chat_handler, session_writer, "Chat",
                                        P)

                        # New Like & Search Commands
                        # Note: Check /likecount BEFORE /like to avoid conflicts
                        if inPuTMsG.startswith("/likecount"):
                            parts = inPuTMsG.split()
                            if len(parts) >= 2:
                                target_uid = parts[1]
                                # Support region parameter: /likecount <uid> <region>
                                # Default: SG (Singapore) server
                                region = parts[2].upper() if len(
                                    parts) >= 3 else "SG"

                                print(
                                    f"[LIKE] 📊 Checking like count for UID: {target_uid} on {region} server"
                                )
                                like_count = await get_like_count(
                                    target_uid, region.lower())
                                if like_count is not None:
                                    message = f"[B][C]{generate_color_variant()}\n💖 Like Count\n\n[FFFF00]UID: {target_uid}\n[00FF00]Likes: {like_count}\n[FF00FF]Region: {region}"
                                else:
                                    message = f"[B][C]{generate_color_variant()}\n[FF0000]Failed to get like count!\n[FFFFFF]UID: {target_uid}\nRegion: {region}"
                                P = await SEndMsG(response.Data.chat_type,
                                                  message, uid, chat_id, key,
                                                  iv)
                                await transmit_network_packet(
                                    chat_handler, session_writer, "Chat", P)

                        elif inPuTMsG.startswith("/like"):
                            parts = inPuTMsG.split()
                            if len(parts) < 2:
                                # Show usage help if UID not provided
                                message = f"[B][C]{generate_color_variant()}\n\n[FF0000]❌ Invalid Usage![FFFFFF]\n\n[FFFF00]Correct Format:[FFFFFF]\n/like <uid> [region]\n\n[00FFFF]Examples:[FFFFFF]\n• /like 123456789\n• /like 123456789 SG\n• /like 123456789 IND\n\n[00FF00]Type /help for more info![FFFFFF]"
                                P = await SEndMsG(response.Data.chat_type,
                                                  message, uid, chat_id, key,
                                                  iv)
                                await transmit_network_packet(
                                    chat_handler, session_writer, "Chat", P)
                            elif len(parts) >= 2:
                                target_uid = parts[1]
                                # Support region parameter: /like <uid> <region>
                                # Default: SG (Singapore) server
                                region = parts[2].upper() if len(
                                    parts) >= 3 else "SG"

                                if not LIKE_BOT_ACCOUNTS:
                                    message = f"[B][C]{generate_color_variant()}\n[FF0000]No like bots configured!\n[FFFFFF]Add accounts in like_bot_accounts.py"
                                    P = await SEndMsG(response.Data.chat_type,
                                                      message, uid, chat_id,
                                                      key, iv)
                                    await transmit_network_packet(
                                        chat_handler, session_writer, "Chat",
                                        P)
                                else:
                                    # Capture variables before creating background task
                                    chat_type_captured = response.Data.chat_type
                                    uid_captured = uid
                                    chat_id_captured = chat_id
                                    key_captured = key
                                    iv_captured = iv
                                    target_uid_captured = target_uid
                                    region_captured = region

                                    # Create background task for like sending
                                    # This allows other commands to run concurrently
                                    async def send_likes_background():
                                        # Randomly select maximum 100 accounts from available pool
                                        max_accounts_to_use = 100
                                        total_available = len(
                                            LIKE_BOT_ACCOUNTS)

                                        # If we have more than 100 accounts, randomly select 100
                                        if total_available > max_accounts_to_use:
                                            selected_accounts = random.sample(
                                                LIKE_BOT_ACCOUNTS,
                                                max_accounts_to_use)
                                            accounts_to_use = selected_accounts
                                        else:
                                            # Use all available if less than 100
                                            accounts_to_use = LIKE_BOT_ACCOUNTS

                                        total_bots = len(accounts_to_use)
                                        print(
                                            f"[LIKE] 💖 Randomly selected {total_bots} accounts from {total_available} total"
                                        )
                                        print(
                                            f"[LIKE] 💖 Sending {total_bots} likes to UID: {target_uid_captured} on {region_captured} server"
                                        )

                                        # Send initial message
                                        message = f"[B][C]{generate_color_variant()}\n💖 Sending Likes...\n\n[FFFF00]Target: {target_uid_captured}\n[00FF00]Bots: {total_bots}/{total_available}\n[FF00FF]Region: {region_captured} (SG Server)\n\n[FFFFFF]Please wait..."
                                        P = await SEndMsG(
                                            chat_type_captured, message,
                                            uid_captured, chat_id_captured,
                                            key_captured, iv_captured)
                                        await transmit_network_packet(
                                            chat_handler, session_writer,
                                            "Chat", P)

                                        # Send likes one by one for maximum speed
                                        batch_size = 1  # Single account per batch = fastest
                                        results = []
                                        successful_accounts = []
                                        failed_accounts = []

                                        for i in range(0, len(accounts_to_use),
                                                       batch_size):
                                            batch = accounts_to_use[i:i +
                                                                    batch_size]
                                            tasks = []
                                            batch_uids = []

                                            for bot_uid_to_use, bot_password_to_use in batch:
                                                # Skip empty accounts
                                                if not bot_uid_to_use or not bot_password_to_use:
                                                    continue

                                                task = send_like_to_player(
                                                    target_uid_captured,
                                                    bot_uid_to_use,
                                                    bot_password_to_use,
                                                    region_captured.lower())
                                                tasks.append(task)
                                                batch_uids.append(
                                                    bot_uid_to_use)

                                            # Process this batch
                                            if tasks:
                                                batch_results = await asyncio.gather(
                                                    *tasks,
                                                    return_exceptions=True)

                                                # Track successful and failed accounts
                                                for idx, result in enumerate(
                                                        batch_results):
                                                    if result is True:
                                                        successful_accounts.append(
                                                            batch_uids[idx])
                                                    else:
                                                        failed_accounts.append(
                                                            batch_uids[idx])

                                                results.extend(batch_results)

                                            # Minimal delay between accounts for speed
                                            if i + batch_size < len(
                                                    accounts_to_use):
                                                processed = i + len(batch)
                                                success_so_far = sum(
                                                    1 for r in results
                                                    if r is True)
                                                print(
                                                    f"[LIKE] 📊 Progress: {processed}/{total_bots} | ✅ Success: {success_so_far}"
                                                )
                                                await asyncio.sleep(
                                                    1.5
                                                )  # 1.5 second delay for faster sending

                                        # Count successes
                                        success_count = len(
                                            successful_accounts)
                                        failed_count = len(failed_accounts)

                                        # Send final result message
                                        message = f"[B][C]{generate_color_variant()}\n✅ Like Sending Complete!\n\n[FFFFFF]Target: {target_uid_captured}\n[FF00FF]Region: {region_captured}\n\n[FFFF00]Selected: {total_bots}/{total_available} accounts\n[00FF00]✓ Success: {success_count}\n[FF0000]✗ Failed: {failed_count}"
                                        P = await SEndMsG(
                                            chat_type_captured, message,
                                            uid_captured, chat_id_captured,
                                            key_captured, iv_captured)
                                        await transmit_network_packet(
                                            chat_handler, session_writer,
                                            "Chat", P)

                                        print(
                                            f"[LIKE] ✅ Completed! Used {total_bots} from {total_available} accounts | Success: {success_count}, Failed: {failed_count}"
                                        )

                                    # Run in background - don't await!
                                    task = asyncio.create_task(
                                        send_likes_background())
                                    running_tasks.add(task)
                                    task.add_done_callback(
                                        running_tasks.discard)

                                    print(
                                        f"[LIKE] ⚡ Command started in background - other commands will work!"
                                    )

                        if inPuTMsG.startswith("/search"):
                            parts = inPuTMsG.split()
                            if len(parts) < 2:
                                # Show usage help if UID not provided
                                message = f"[B][C]{generate_color_variant()}\n\n[FF0000]❌ Invalid Usage![FFFFFF]\n\n[FFFF00]Correct Format:[FFFFFF]\n/search <uid> [region]\n\n[00FFFF]Examples:[FFFFFF]\n• /search 123456789\n• /search 123456789 SG\n• /search 123456789 BD\n\n[00FF00]Type /help for more info![FFFFFF]"
                                P = await SEndMsG(response.Data.chat_type,
                                                  message, uid, chat_id, key,
                                                  iv)
                                await transmit_network_packet(
                                    chat_handler, session_writer, "Chat", P)
                            elif len(parts) >= 2:
                                target_uid = parts[1]
                                # Support region parameter: /search <uid> <region>
                                # Default: SG (Singapore) server
                                region = parts[2].upper() if len(
                                    parts) >= 3 else "SG"

                                print(
                                    f"[SEARCH] 🔍 Searching player UID: {target_uid} in {region} server"
                                )
                                player_data = await search_player(
                                    target_uid, region.lower())
                                if player_data and "basicInfo" in player_data:
                                    basic = player_data["basicInfo"]
                                    nickname = basic.get("nickname", "Unknown")
                                    level = basic.get("level", "?")
                                    likes = basic.get("liked", 0)
                                    message = f"[B][C]{generate_color_variant()}\n🔍 Player Found!\n\n[00FF00]Name: {nickname}\n[FFFF00]Level: {level}\n[FF00FF]Likes: {likes}\n[FFFFFF]Region: {region}"
                                else:
                                    message = f"[B][C]{generate_color_variant()}\n[FF0000]Player not found!\n[FFFFFF]UID: {target_uid}\nRegion: {region}"
                                P = await SEndMsG(response.Data.chat_type,
                                                  message, uid, chat_id, key,
                                                  iv)
                                await transmit_network_packet(
                                    chat_handler, session_writer, "Chat", P)

                        # New @a command - Automated emotes with region support
                        # Usage: @a <uid> <emote_id> [region]
                        # Region: IND, BD, or default (leave empty for default)
                        if inPuTMsG.startswith("@a"):
                            parts = inPuTMsG.split()
                            if len(parts) >= 3:
                                try:
                                    target_uid = int(parts[1])
                                    emote_id = int(parts[2])
                                    region = parts[3].upper() if len(
                                        parts) >= 4 else "default"

                                    print(
                                        f"[EMOTE] Sending emote {emote_id} to UID: {target_uid} (Region: {region})"
                                    )

                                    # Send emote packet with region support
                                    emote_packet = await Emote_k(
                                        target_uid, emote_id, key, iv, region)
                                    await transmit_network_packet(
                                        chat_handler, session_writer, "Online",
                                        emote_packet)

                                    # Send success message
                                    message = f"[B][C]{generate_color_variant()}\n✅ Emote Sent!\n\n[FFFF00]Target: {xMsGFixinG(target_uid)}\n[00FF00]Emote ID: {emote_id}\n[FF00FF]Region: {region}"
                                    P = await SEndMsG(response.Data.chat_type,
                                                      message, uid, chat_id,
                                                      key, iv)
                                    await transmit_network_packet(
                                        chat_handler, session_writer, "Chat",
                                        P)

                                    print(
                                        f"[EMOTE] ✅ Emote sent successfully!")
                                except ValueError:
                                    message = f"[B][C]{generate_color_variant()}\n[FF0000]Invalid command format!\n[FFFFFF]Usage: @a <uid> <emote_id> [region]\nExample: @a 123456789 909000001 BD"
                                    P = await SEndMsG(response.Data.chat_type,
                                                      message, uid, chat_id,
                                                      key, iv)
                                    await transmit_network_packet(
                                        chat_handler, session_writer, "Chat",
                                        P)
                                except Exception as e:
                                    print(f"[EMOTE] Error sending emote: {e}")
                                    message = f"[B][C]{generate_color_variant()}\n[FF0000]Error sending emote!\n[FFFFFF]{str(e)}"
                                    P = await SEndMsG(response.Data.chat_type,
                                                      message, uid, chat_id,
                                                      key, iv)
                                    await transmit_network_packet(
                                        chat_handler, session_writer, "Chat",
                                        P)
                            else:
                                message = f"[B][C]{generate_color_variant()}\n[FF0000]Missing parameters!\n[FFFFFF]Usage: @a <uid> <emote_id> [region]\nExample: @a 123456789 909000001 BD"
                                P = await SEndMsG(response.Data.chat_type,
                                                  message, uid, chat_id, key,
                                                  iv)
                                await transmit_network_packet(
                                    chat_handler, session_writer, "Chat", P)

                        # New @info command - Get player information
                        # Usage: @info <uid>
                        if inPuTMsG.startswith("@info"):
                            parts = inPuTMsG.split()
                            if len(parts) < 2:
                                # Show usage help if UID not provided
                                message = f"[B][C]{generate_color_variant()}\n\n[FF0000]❌ Invalid Usage![FFFFFF]\n\n[FFFF00]Correct Format:[FFFFFF]\n@info <uid>\n\n[00FFFF]Example:[FFFFFF]\n• @info 123456789\n\n[FFFFFF]Get detailed player information including name, level, guild, and more!\n\n[00FF00]Type /help for more info![FFFFFF]"
                                P = await SEndMsG(response.Data.chat_type,
                                                  message, uid, chat_id, key,
                                                  iv)
                                await transmit_network_packet(
                                    chat_handler, session_writer, "Chat", P)
                            elif len(parts) >= 2:
                                try:
                                    target_uid = int(parts[1])
                                    print(
                                        f"[INFO] Getting player info for UID: {target_uid}"
                                    )

                                    # Get token from environment variable
                                    api_token = get_api_token()
                                    if not api_token:
                                        message = f"[B][C]{generate_color_variant()}\n[FF0000]API Token not configured!\n[FFFFFF]Please set FF_API_TOKEN environment variable"
                                        P = await SEndMsG(
                                            response.Data.chat_type, message,
                                            uid, chat_id, key, iv)
                                        await transmit_network_packet(
                                            chat_handler, session_writer,
                                            "Chat", P)
                                    else:
                                        # Get player information
                                        player_info = await get_player_info(
                                            target_uid, api_token)

                                        # Send player info message
                                        P = await SEndMsG(
                                            response.Data.chat_type,
                                            player_info, uid, chat_id, key, iv)
                                        await transmit_network_packet(
                                            chat_handler, session_writer,
                                            "Chat", P)

                                        print(
                                            f"[INFO] ✅ Player info sent successfully!"
                                        )
                                except ValueError:
                                    message = f"[B][C]{generate_color_variant()}\n[FF0000]Invalid UID format!\n[FFFFFF]Usage: @info <uid>\nExample: @info 123456789"
                                    P = await SEndMsG(response.Data.chat_type,
                                                      message, uid, chat_id,
                                                      key, iv)
                                    await transmit_network_packet(
                                        chat_handler, session_writer, "Chat",
                                        P)
                                except Exception as e:
                                    print(
                                        f"[INFO] Error getting player info: {e}"
                                    )
                                    message = f"[B][C]{generate_color_variant()}\n[FF0000]Error getting player info!\n[FFFFFF]{str(e)}"
                                    P = await SEndMsG(response.Data.chat_type,
                                                      message, uid, chat_id,
                                                      key, iv)
                                    await transmit_network_packet(
                                        chat_handler, session_writer, "Chat",
                                        P)
                            else:
                                message = f"[B][C]{generate_color_variant()}\n[FF0000]Missing UID parameter!\n[FFFFFF]Usage: @info <uid>\nExample: @info 123456789"
                                P = await SEndMsG(response.Data.chat_type,
                                                  message, uid, chat_id, key,
                                                  iv)
                                await transmit_network_packet(
                                    chat_handler, session_writer, "Chat", P)

                        # New @emote command - Send multiple emotes with region support
                        # Usage: @emote <uid1> [uid2] [uid3] [uid4] [uid5] <emote_id> [region]
                        if inPuTMsG.startswith("@emote"):
                            parts = inPuTMsG.split()
                            if len(parts) >= 3:
                                try:
                                    # Parse UIDs and emote ID
                                    uids_to_emote = []
                                    emote_id = int(
                                        parts[-1]) if parts[-1].isdigit(
                                        ) else None
                                    region = "default"

                                    # Check if last parameter is region
                                    if not parts[-1].isdigit() and len(
                                            parts) >= 3:
                                        region = parts[-1].upper()
                                        emote_id = int(parts[-2])
                                        uid_parts = parts[1:-2]
                                    else:
                                        emote_id = int(parts[-1])
                                        uid_parts = parts[1:-1]

                                    # Convert UIDs to integers
                                    for uid_str in uid_parts:
                                        try:
                                            uids_to_emote.append(int(uid_str))
                                        except ValueError:
                                            pass

                                    if not uids_to_emote or not emote_id:
                                        raise ValueError("Invalid parameters")

                                    print(
                                        f"[EMOTE] Sending emote {emote_id} to {len(uids_to_emote)} player(s) (Region: {region})"
                                    )

                                    # Send initial message
                                    message = f"[B][C]{generate_color_variant()}\n⏳ Sending emotes...\n\n[FFFF00]Targets: {len(uids_to_emote)}\n[00FF00]Emote ID: {emote_id}\n[FF00FF]Region: {region}"
                                    P = await SEndMsG(response.Data.chat_type,
                                                      message, uid, chat_id,
                                                      key, iv)
                                    await transmit_network_packet(
                                        chat_handler, session_writer, "Chat",
                                        P)

                                    # Send emotes to all UIDs
                                    for target_uid in uids_to_emote:
                                        emote_packet = await Emote_k(
                                            target_uid, emote_id, key, iv,
                                            region)
                                        await transmit_network_packet(
                                            chat_handler, session_writer,
                                            "Online", emote_packet)
                                        await asyncio.sleep(
                                            0.3)  # Small delay between emotes

                                    # Send success message
                                    formatted_uids = "\n".join([
                                        f" • {xMsGFixinG(u)}"
                                        for u in uids_to_emote
                                    ])
                                    message = f"[B][C]{generate_color_variant()}\n✅ Emotes Sent!\n\n[FFFF00]Targets:\n{formatted_uids}\n\n[00FF00]Emote ID: {emote_id}\n[FF00FF]Region: {region}"
                                    P = await SEndMsG(response.Data.chat_type,
                                                      message, uid, chat_id,
                                                      key, iv)
                                    await transmit_network_packet(
                                        chat_handler, session_writer, "Chat",
                                        P)

                                    print(
                                        f"[EMOTE] ✅ Sent emotes to {len(uids_to_emote)} player(s) successfully!"
                                    )
                                except ValueError:
                                    message = f"[B][C]{generate_color_variant()}\n[FF0000]Invalid command format!\n[FFFFFF]Usage: @emote <uid1> [uid2] ... <emote_id> [region]\nExample: @emote 123456789 987654321 909000001 BD"
                                    P = await SEndMsG(response.Data.chat_type,
                                                      message, uid, chat_id,
                                                      key, iv)
                                    await transmit_network_packet(
                                        chat_handler, session_writer, "Chat",
                                        P)
                                except Exception as e:
                                    print(f"[EMOTE] Error sending emotes: {e}")
                                    message = f"[B][C]{generate_color_variant()}\n[FF0000]Error sending emotes!\n[FFFFFF]{str(e)}"
                                    P = await SEndMsG(response.Data.chat_type,
                                                      message, uid, chat_id,
                                                      key, iv)
                                    await transmit_network_packet(
                                        chat_handler, session_writer, "Chat",
                                        P)
                            else:
                                message = f"[B][C]{generate_color_variant()}\n[FF0000]Missing parameters!\n[FFFFFF]Usage: @emote <uid1> [uid2] ... <emote_id> [region]\nExample: @emote 123456789 987654321 909000001 BD"
                                P = await SEndMsG(response.Data.chat_type,
                                                  message, uid, chat_id, key,
                                                  iv)
                                await transmit_network_packet(
                                    chat_handler, session_writer, "Chat", P)

                        response = None

            chat_handler.close()
            await chat_handler.wait_closed()
            chat_handler = None

        except Exception as e:
            print(
                f"[NETWORK] Communication channel connection failure at {ip}:{port} - Error: {e}"
            )
            chat_handler = None
        await asyncio.sleep(reconnect_delay)


async def initialize_gaming_session():
    global bot_uid_global, bot_password_global

    # Use the MAIN_BOT_ACCOUNT for the main bot connection
    user_id, auth_key = MAIN_BOT_ACCOUNT
    bot_uid_global = user_id
    bot_password_global = auth_key

    print(f"[AUTHENTICATION] Starting main bot with UID: {user_id}")
    print(
        f"[AUTHENTICATION] Available like bot accounts: {len(LIKE_BOT_ACCOUNTS)}"
    )

    session_identifier, access_credential = await authenticate_user_credentials(
        user_id, auth_key)
    if not session_identifier or not access_credential:
        print(
            "[AUTHENTICATION] Error: Invalid user account credentials provided for system access"
        )
        return None

    auth_payload = await prepare_authentication_payload(
        session_identifier, access_credential)
    auth_response = await submit_authentication_request(auth_payload)
    if not auth_response:
        print(
            "[AUTHENTICATION] Error: Target user account is suspended or not registered in the system"
        )
        return None

    parsed_auth = await parse_authentication_response(auth_response)
    server_url = parsed_auth.url
    session_token = parsed_auth.token
    target_account = parsed_auth.account_uid
    encryption_key = parsed_auth.key
    init_vector = parsed_auth.iv
    time_stamp = parsed_auth.timestamp

    session_config = await retrieve_session_configuration(
        server_url, auth_payload, session_token)
    if not session_config:
        print(
            "[AUTHENTICATION] Error: Failed to retrieve server connection endpoints from authentication data"
        )
        return None
    decoded_config = await decode_session_data(session_config)
    online_endpoint = decoded_config.Online_IP_Port
    chat_endpoint = decoded_config.AccountIP_Port
    online_ip, online_port = online_endpoint.split(":")
    chat_ip, chat_port = chat_endpoint.split(":")
    print(
        f"[AUTHENTICATION] Session token successfully generated: {session_token}"
    )
    connection_token = await xAuThSTarTuP(int(target_account), session_token,
                                          int(time_stamp), encryption_key,
                                          init_vector)
    ready_event = asyncio.Event()

    task1 = asyncio.create_task(
        establish_chat_connection(chat_ip, chat_port, connection_token,
                                  encryption_key, init_vector, decoded_config,
                                  ready_event))
    await ready_event.wait()
    await asyncio.sleep(1)
    task2 = asyncio.create_task(
        establish_real_time_connection(online_ip, online_port, encryption_key,
                                       init_vector, connection_token))

    os.system("clear")
    print(render("DELTA LIKE BOT", colors=["white", "red"], align="center"))
    print("")
    print(
        f"[SYSTEM] Bot initialization complete - establishing connection to target user: {target_account}\n"
    )
    print("[SYSTEM] Bot status: Online, authenticated, and fully operational")
    await asyncio.gather(task1, task2)


async def start_gaming_assistant():
    while True:
        try:
            await asyncio.wait_for(initialize_gaming_session(),
                                   timeout=7 * 60 * 60)
        except asyncio.TimeoutError:
            print("[AUTH] Token expired - restarting bot session")
        except Exception as e:
            print(f"[ERROR] TCP connection error - {e} => Restarting bot...")


if __name__ == "__main__":
    asyncio.run(start_gaming_assistant())
