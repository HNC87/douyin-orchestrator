import sqlite3, time
db = r'D:\douyin\douyin-agent-master\backend\app\chatgroup.db'
conn = sqlite3.connect(db)
c = conn.cursor()

# Delete corrupted tasks (3-8)
c.execute('DELETE FROM monitor_tasks WHERE id >= 3')
conn.commit()

# Insert correct quant-trading keywords
keywords = ['AI量化交易','Python量化','量化策略','程序化交易','AI交易模型','量化投资']
now = time.strftime('%Y-%m-%d %H:%M:%S.000000')
for kw in keywords:
    c.execute("INSERT INTO monitor_tasks (keyword, requested_count, status, created_at, updated_at) VALUES (?,50,'pending',?,?)",
              (kw, now, now))
conn.commit()

print('Monitor tasks after fix:')
c.execute('SELECT id, keyword, status FROM monitor_tasks')
for r in c.fetchall():
    print(f'  Task {r[0]}: [{r[1]}] status={r[2]}')
conn.close()
