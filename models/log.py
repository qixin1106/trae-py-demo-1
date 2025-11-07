from tortoise import fields, models

class InventoryLog(models.Model):
    id = fields.IntField(pk=True)
    product = fields.ForeignKeyField("models.Product", related_name="logs", on_delete=fields.CASCADE)
    action = fields.CharField(max_length=20)  # in, out, alert
    quantity = fields.IntField()
    previous_quantity = fields.IntField()
    current_quantity = fields.IntField()
    user = fields.ForeignKeyField("models.User", related_name="logs", on_delete=fields.CASCADE, null=True)
    reason = fields.TextField(null=True)
    created_at = fields.DatetimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.product.name} - {self.action}: {self.quantity} ({self.created_at})"
