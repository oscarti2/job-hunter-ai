from database import get_connection

conn = get_connection()
cursor = conn.cursor()
cursor.execute('SELECT id, title, score_claude FROM jobs WHERE score_claude IS NOT NULL LIMIT 5')
rows = cursor.fetchall()
print(f"Ofertas con score_claude guardado: {len(rows)}")
for row in rows:
    print(f"  {row[1]} → {row[2]}")
conn.close()