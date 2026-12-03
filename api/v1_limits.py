"""Persistent login limits; the HTTP boundary always uses the fixed owner bucket."""
def login_allowed(c, now, *, bucket='owner'):
    row=c.execute('INSERT INTO aw_v1.login_limits VALUES (%s,1,%s) ON CONFLICT(bucket) DO UPDATE SET attempts=CASE WHEN login_limits.expiry<=%s THEN 1 ELSE login_limits.attempts+1 END,expiry=CASE WHEN login_limits.expiry<=%s THEN EXCLUDED.expiry ELSE login_limits.expiry END RETURNING attempts',
                  (bucket,now+60,now,now)).fetchone()
    return row['attempts']<=10
