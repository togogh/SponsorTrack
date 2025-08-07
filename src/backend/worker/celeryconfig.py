from backend.core.session import get_db_url

broker_url = "pyamqp://guest@localhost//"

result_backend = get_db_url()

database_table_schemas = {
    "task": "celery",
    "group": "celery",
}

database_table_names = {
    "task": "taskmeta",
    "group": "groupmeta",
}
