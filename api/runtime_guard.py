"""Fail closed when the database identity or privileges differ from the expected restricted role."""
SQL = """SELECT current_user AS identity, session_user AS login_identity,
 current_database() AS db, rolcanlogin, rolsuper, rolcreatedb, rolcreaterole,
 rolbypassrls, rolinherit, EXISTS(SELECT 1 FROM pg_auth_members WHERE member=r.oid) AS has_membership
 FROM pg_roles r WHERE rolname=current_user"""
def safe_runtime(row, expected_role):
    return bool(row and row['identity']==row['login_identity']==expected_role
        and row['db']=='aw_owner' and row['rolcanlogin'] is True
        and all(row[k] is False for k in ('rolsuper','rolcreatedb','rolcreaterole','rolbypassrls','rolinherit','has_membership')))
