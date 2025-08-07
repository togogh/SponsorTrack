from backend.core.session import get_db_url

broker_url = "pyamqp://guest@localhost//"

database_engine_options = {"echo": True}

result_backend = get_db_url(url_type="celery")

# database_table_schemas = {
#     "task": "celery",
#     "group": "celery",
# }

# database_table_names = {
#     "task": "taskmeta",
#     "group": "groupmeta",
# }

imports = ("backend.worker.tasks",)

database_create_tables_at_setup = True
