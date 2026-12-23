from entity.edit_operation import DeleteOperation, InsertOperation
from entity.user import User

operations = [
    InsertOperation(position_index=5, content=" World"),
    DeleteOperation(position_index=0, content="H"),
    InsertOperation(position_index=0, content="J"),
]

text = "Hello"
for op in operations:
    text = op.apply(text)
    print(op.op_type, "->", text)

try:
    User(email="wrong-email")
except ValueError as error:
    print("Rejected:", error)
