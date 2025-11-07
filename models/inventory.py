from tortoise import fields, models

class Inventory(models.Model):
    id = fields.IntField(pk=True)
    product = fields.ForeignKeyField("models.Product", related_name="inventory", on_delete=fields.CASCADE)
    quantity = fields.IntField(default=0)
    threshold = fields.IntField(default=10)  # Alert when quantity below this
    last_updated = fields.DatetimeField(auto_now=True)

    def __str__(self):
        return f"{self.product.name}: {self.quantity}"
