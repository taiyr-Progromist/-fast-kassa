import hashlib,hmac,secrets,time
def hash_secret(value):
    salt=secrets.token_hex(16)
    digest=hashlib.pbkdf2_hmac("sha256",value.encode(),salt.encode(),200000).hex()
    return f"{salt}${digest}"
def verify_secret(value,stored):
    try:
        salt,digest=stored.split("$",1)
        check=hashlib.pbkdf2_hmac("sha256",value.encode(),salt.encode(),200000).hex()
        return hmac.compare_digest(check,digest)
    except Exception: return False
_attempts={}
def check_attempt(user_id,success):
    now=time.time(); count,until=_attempts.get(user_id,(0,0))
    if now<until: return False,int(until-now)+1
    if success: _attempts[user_id]=(0,0); return True,0
    count+=1
    if count>=5: _attempts[user_id]=(0,now+900); return False,900
    _attempts[user_id]=(count,0); return True,5-count
