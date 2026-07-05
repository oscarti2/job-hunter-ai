from database import get_connection

conn = get_connection()
try:
    conn.execute('ALTER TABLE jobs ADD COLUMN score_claude REAL')
    print('Columna score_claude añadida')
except:
    print('score_claude ya existe')

try:
    conn.execute('ALTER TABLE jobs ADD COLUMN score_claude_justification TEXT')
    print('Columna score_claude_justification añadida')
except:
    print('score_claude_justification ya existe')

conn.commit()
conn.close()