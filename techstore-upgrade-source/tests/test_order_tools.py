
from order_tools import check_order, get_tracking

print("Testing order tools")
print("-------------------")

print("\nCorrect email:")
print(check_order(5, "ahmad@gmail.com"))

print("\nIncorrect email:")
print(check_order(5, "wrong@gmail.com"))

print("\nTracking information:")
print(get_tracking(5, "ahmad@gmail.com"))

print("\nOrder without tracking:")
print(get_tracking(6, "ali@gmail.com"))
