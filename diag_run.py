from database import get_schema
from gemini_agent import generate_sql
from sql_validator import validate_sql
from database import execute_query

q = 'Which department has the highest average salary, and how much is it?'
schema = get_schema()
sql = generate_sql(q, schema)
print('SQL_START')
print(sql)
print('SQL_END')
print('VALID=', validate_sql(sql)[0])
try:
    result = execute_query(sql)
    print('RESULT=', result)
except Exception:
    import traceback
    traceback.print_exc()
