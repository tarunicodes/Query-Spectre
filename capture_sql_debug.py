from database import get_schema
from gemini_agent import generate_sql

q = 'Which department has the highest average salary, and how much is it?'
schema = get_schema()
sql = generate_sql(q, schema)
with open('capture_sql.txt', 'w', encoding='utf-8') as f:
    f.write(sql)
print('CAPTURED')
