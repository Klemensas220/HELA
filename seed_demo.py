from backend import database as db

def main():
    db.create_database()
    for client_id in (1, 2):
        if db.get_expenses(client_id):
            print(f'Klientas {client_id}: jau yra išlaidų, praleidžiama.')
            continue
        for month, total in enumerate([400, 450, 500, 550, 600, 650, 950] if client_id == 1 else [400, 410, 390, 400, 410, 400, 420], 1):
            for category, share in [('Maistas', .35), ('Būstas', .35), ('Pramogos', .20), ('Kita', .10)]:
                db.add_expense(client_id, round(total * share, 2), category, 'Demonstraciniai duomenys', f'2026-{month:02d}-10')
        print(f'Klientas {client_id}: įkelti 7 mėnesių duomenys.')


if __name__ == '__main__':
    main()
