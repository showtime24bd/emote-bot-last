"""
Free Fire Player Utilities
Implements player information retrieval, likes, and API functions
"""

import requests
import re
import binascii
import json
import os
from network_utils import EnC_AEs, EnC_Uid, DeCode_PackEt, xMsGFixinG
from datetime import datetime

urllib3 = requests.packages.urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


def get_api_token():
    """
    Get API token from environment variable
    Security improvement: Use environment variable instead of external API
    """
    token = os.getenv("FF_API_TOKEN", "")
    if not token:
        print("[WARNING] FF_API_TOKEN environment variable not set. Some features may not work.")
        return None
    return token.strip()


def equip_emote(jwt_token, base_url):
    """
    Equip emote via API
    Args:
        jwt_token: JWT authentication token
        base_url: Base URL for the API
    """
    url = f"{base_url}/ChooseEmote"
    
    headers = {
        "Accept-Encoding": "gzip",
        "Authorization": f"Bearer {jwt_token}",
        "Connection": "Keep-Alive",
        "Content-Type": "application/x-www-form-urlencoded",
        "Expect": "100-continue",
        "ReleaseVersion": "OB50",
        "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 9; G011A Build/PI)",
        "X-GA": "v1 1",
        "X-Unity-Version": "2018.4.11f1",
    }
    
    data = bytes.fromhex("CA F6 83 22 2A 25 C7 BE FE B5 1F 59 54 4D B3 13")
    
    try:
        response = requests.post(url, headers=headers, data=data, verify=False)
        return response.status_code in [200, 201]
    except Exception as e:
        print(f"[ERROR] Failed to equip emote: {e}")
        return False


async def get_player_name(uid, token):
    """
    Get player name by UID
    Args:
        uid: Player UID
        token: Authentication token
    Returns:
        Player name or empty string
    """
    try:
        encoded_uid = await EnC_Uid(uid, Tp="Uid")
        data = bytes.fromhex(await EnC_AEs(f"08{encoded_uid}1007"))
    except Exception as e:
        print(f"[ERROR] Failed to encode UID: {e}")
        return ""
    
    url = "https://clientbp.common.ggbluefox.com/GetPlayerPersonalShow"
    headers = {
        "X-Unity-Version": "2018.4.11f1",
        "ReleaseVersion": "OB50",
        "Content-Type": "application/x-www-form-urlencoded",
        "X-GA": "v1 1",
        "Authorization": f"Bearer {token}",
        "Content-Length": str(len(data)),
        "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 7.1.2; ASUS_Z01QD Build/QKQ1.190825.002)",
        "Host": "clientbp.ggblueshark.com",
        "Connection": "Keep-Alive",
        "Accept-Encoding": "gzip"
    }
    
    try:
        response = requests.post(url, headers=headers, data=data, verify=False)
        if response.status_code in [200, 201]:
            packet = binascii.hexlify(response.content).decode("utf-8")
            decoded_data = json.loads(await DeCode_PackEt(packet))
            try:
                player_name = decoded_data["1"]["data"]["3"]["data"]
                return player_name
            except:
                return ""
        return ""
    except Exception as e:
        print(f"[ERROR] Failed to get player name: {e}")
        return ""


async def get_player_info(uid, token):
    """
    Get detailed player information
    Args:
        uid: Player UID
        token: Authentication token
    Returns:
        Formatted player information string
    """
    try:
        encoded_uid = await EnC_Uid(uid, Tp="Uid")
        data = bytes.fromhex(await EnC_AEs(f"08{encoded_uid}1007"))
    except Exception as e:
        print(f"[ERROR] Failed to encode UID: {e}")
        return "\n[b][c][FFD700]Failed getting player info!\n"
    
    url = "https://clientbp.common.ggbluefox.com/GetPlayerPersonalShow"
    headers = {
        "X-Unity-Version": "2018.4.11f1",
        "ReleaseVersion": "OB50",
        "Content-Type": "application/x-www-form-urlencoded",
        "X-GA": "v1 1",
        "Authorization": f"Bearer {token}",
        "Content-Length": str(len(data)),
        "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 7.1.2; ASUS_Z01QD Build/QKQ1.190825.002)",
        "Host": "clientbp.ggblueshark.com",
        "Connection": "Keep-Alive",
        "Accept-Encoding": "gzip"
    }
    
    try:
        response = requests.post(url, headers=headers, data=data, verify=False)
        if response.status_code not in [200, 201]:
            return "\n[b][c][FFD700]Failed getting player info!\n"
        
        packet = binascii.hexlify(response.content).decode("utf-8")
        player_data = json.loads(await DeCode_PackEt(packet))
        
        no_clan = False
        try:
            player_uid = str(player_data["1"]["data"]["1"]["data"])
            player_likes = player_data["1"]["data"]["21"]["data"]
            player_name = player_data["1"]["data"]["3"]["data"]
            player_server = player_data["1"]["data"]["5"]["data"]
            player_bio = player_data["9"]["data"]["9"]["data"]
            player_level = player_data["1"]["data"]["6"]["data"]
            account_date = datetime.fromtimestamp(player_data["1"]["data"]["44"]["data"]).strftime("%I:%M %p - %d/%m/%y")
            last_login = datetime.fromtimestamp(player_data["1"]["data"]["24"]["data"]).strftime("%I:%M %p - %d/%m/%y")
            
            try:
                clan_id = player_data["6"]["data"]["1"]["data"]
                clan_name = player_data["6"]["data"]["2"]["data"]
                clan_leader = player_data["6"]["data"]["3"]["data"]
                clan_level = player_data["6"]["data"]["4"]["data"]
                clan_members_num = player_data["6"]["data"]["6"]["data"]
                clan_leader_name = player_data["7"]["data"]["3"]["data"]
            except:
                no_clan = True
            
            if no_clan:
                info = f"""
[b][c][90EE90] [Successfully] - Got Player Info!

[FFFF00][1] - Profile Info:
[ffffff]
 Name: {player_name}
 UID: {xMsGFixinG(player_uid)}
 Likes: {xMsGFixinG(player_likes)}
 Level: {player_level}
 Server: {player_server}
 Bio: {player_bio}
 Created: {account_date}
 Last Login: {last_login}

  [90EE90]Dev: C4 Team Official
"""
            else:
                info = f"""
[b][c][90EE90] [Successfully] - Got Player Info!

[FFFF00][1] - Profile Info:
[ffffff]
 Name: {player_name}
 UID: {xMsGFixinG(player_uid)}
 Likes: {xMsGFixinG(player_likes)}
 Level: {player_level}
 Server: {player_server}
 Bio: {player_bio}
 Created: {account_date}
 Last Login: {last_login}

[b][c][FFFF00][2] - Guild Info:
[ffffff]
 Guild Name: {clan_name}
 Guild UID: {xMsGFixinG(clan_id)}
 Guild Level: {clan_level}
 Guild Members: {clan_members_num}
 Leader UID: {xMsGFixinG(clan_leader)}
 Leader Name: {clan_leader_name}

  [90EE90]Dev: C4 Team Official
"""
            return info.replace("[i]", "")
        
        except Exception as e:
            print(f"[ERROR] Failed to parse player data: {e}")
            return "\n[b][c][FFD700]Failed getting player info!\n"
    
    except Exception as e:
        print(f"[ERROR] Failed to get player info: {e}")
        return "\n[b][c][FFD700]Failed getting player info!\n"


async def remove_friend(uid, token):
    """
    Remove a friend by UID
    Args:
        uid: Friend UID to remove
        token: Authentication token
    Returns:
        Status message
    """
    print(f"[INFO] Removing friend: {uid}")
    url = "https://clientbp.common.ggbluefox.com/RemoveFriend"
    headers = {
        "X-Unity-Version": "2018.4.11f1",
        "ReleaseVersion": "OB50",
        "Content-Type": "application/x-www-form-urlencoded",
        "X-GA": "v1 1",
        "Authorization": f"Bearer {token}",
        "Content-Length": "16",
        "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 7.1.2; ASUS_Z01QD Build/QKQ1.190825.002)",
        "Host": "clientbp.ggblueshark.com",
        "Connection": "Keep-Alive",
        "Accept-Encoding": "gzip"
    }
    
    try:
        encoded_uid = await EnC_Uid(uid, Tp="Uid")
        data = bytes.fromhex(await EnC_AEs(f"08a7c4839f1e10{encoded_uid}"))
        
        response = requests.post(url, headers=headers, data=data, verify=False)
        if response.status_code == 400 and "BR_FRIEND_NOT_SAME_REGION" in response.text:
            return f"[b][c]ID: {xMsGFixinG(uid)} not in same region!"
        elif response.status_code == 200:
            return f"[b][c]Successfully removed ID: {xMsGFixinG(uid)}!"
        else:
            return "[b][c]Error occurred!"
    except Exception as e:
        print(f"[ERROR] Failed to remove friend: {e}")
        return "[b][c]Error occurred!"
