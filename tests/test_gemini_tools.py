
from gemini_tools import techstore_tool, AVAILABLE_FUNCTIONS

print("TechStore Gemini Tools")
print("----------------------")

for declaration in techstore_tool.function_declarations:
    print("Tool:", declaration.name)

print("\nAvailable Python functions:")

for name in AVAILABLE_FUNCTIONS:
    print(name)
