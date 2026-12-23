"""
Beginner Python Calculator (Console Version)
============================================
Covers basic Python concepts for beginners:
  - Taking user input with input()
  - Converting text to numbers with float()
  - Defining simple functions (add, subtract, multiply, divide)
  - Using if / elif / else conditions
  - Handling errors safely with try / except (invalid numbers & divide-by-zero)
  - Repeating calculations with a while loop
"""


# ==============================================================================
# STEP 1: Define simple functions for each math operation
# ==============================================================================
def add(a: float, b: float) -> float:
    return a + b


def subtract(a: float, b: float) -> float:
    return a - b


def multiply(a: float, b: float) -> float:
    return a * b


def divide(a: float, b: float) -> float | None:
    if b == 0:
        print("Error: Cannot divide by zero!")
        return None
    return a / b


# ==============================================================================
# STEP 2: Helper function to safely read a number from the user
# ==============================================================================
def get_number(prompt: str) -> float:
    while True:
        try:
            # float() lets the user enter whole numbers (10) or decimals (10.5)
            return float(input(prompt))
        except ValueError:
            print("Invalid input! Please enter a valid number.")


# ==============================================================================
# STEP 3: Main calculator loop
# ==============================================================================
def main():
    print("=== Simple Beginner Calculator ===")

    while True:
        # Ask the user for two numbers
        num1 = get_number("\nEnter the first number: ")
        num2 = get_number("Enter the second number: ")

        # Ask which operation to perform
        print("\nChoose an operation:")
        print("  +  Addition")
        print("  -  Subtraction")
        print("  *  Multiplication")
        print("  /  Division")
        operator = input("Enter operator (+, -, *, /): ").strip()

        # Perform the selected calculation
        if operator == "+":
            result = add(num1, num2)
        elif operator == "-":
            result = subtract(num1, num2)
        elif operator == "*":
            result = multiply(num1, num2)
        elif operator == "/":
            result = divide(num1, num2)
        else:
            print("Invalid operator! Please choose +, -, *, or /.")
            continue

        # Show the result (if division succeeded)
        if result is not None:
            print(f"\nResult: {num1} {operator} {num2} = {result}")

        # Ask if the user wants to calculate again
        again = input("\nDo you want to calculate again? (y/n): ").strip().lower()
        if again != "y":
            print("Goodbye!")
            break


# Standard Python entry point
if __name__ == "__main__":
    main()
