from core.models import Model


class EmailLog(Model):
    table_name = "email_logs"
    primary_key = "id"
    fillable = ["recipient", "subject", "body", "status", "error_message"]
