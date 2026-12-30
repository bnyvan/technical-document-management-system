from backend.exceptions import NotFoundError

def get(c, table, id):
    if table not in {'documents', 'issues', 'files'}:
        raise ValueError('Unknown table')
    row = c.execute(f'SELECT * FROM {table} WHERE id=?', (id,)).fetchone()
    if row is None:
        raise NotFoundError('Record not found')
    return row
