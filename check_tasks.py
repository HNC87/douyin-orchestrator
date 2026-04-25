import sqlite3
db = r'D:\douyin\douyin-agent-master\backend\app\chatgroup.db'
conn = sqlite3.connect(db)
c = conn.cursor()
c.execute('SELECT id, keyword, status FROM monitor_tasks')
results = []
for r in c.fetchall():
    results.append(f'Task {r[0]}: kw_len={len(r[1])} status={r[2]}')
with open(r'D:\douyin\orchestrator\tasks_check.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(results))
conn.close()
