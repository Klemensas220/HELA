from pathlib import Path
import secrets

path = Path(__file__).resolve().parent / '.env'
if path.exists():
    print('.env jau egzistuoja – nekeičiamas.')
else:
    password = secrets.token_urlsafe(15)
    path.write_text(f'HELA_JWT_SECRET={secrets.token_urlsafe(48)}\nHELA_DEMO_PASSWORD={password}\n', encoding='utf-8')
    print('Sukurtas .env; demonstracinių naudotojų slaptažodis:', password)
