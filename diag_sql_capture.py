from database import get_schema
from gemini_agent import generate_sql
from sql_validator import validate_sql

q = 'Which department has the highest average salary, and how much is it?'
schema = get_schema()
sql = generate_sql(q, schema)
print('SQL_START')
print(sql)
print('SQL_END')
print('VALID=', validate_sql(sql)[0])
with open('diag_sql_output.txt', 'w', encoding='utf-8') as f:
    f.write(sql)
