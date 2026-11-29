import asyncio
import time


# Function 1
async def check_order_status(order_id):

    print("Checking order status...")

    await asyncio.sleep(3)

    return {
        "order_id": order_id,
        "status": "Shipped",
        "tracking": "TRK1005"
    }


# Function 2
async def get_return_policy():

    print("Retrieving return policy...")

    await asyncio.sleep(3)

    return (
        "Returns are accepted within 7 days "
        "if unused and in original packaging."
    )


# Execute both functions concurrently
async def main():

    start_time = time.time()

    results = await asyncio.gather(
        check_order_status(5),
        get_return_policy()
    )

    print("\nExecution Results")
    print("-----------------")

    print("Order:", results[0])
    print("Return Policy:", results[1])

    end_time = time.time()

    print("\nTotal execution time:", round(end_time - start_time, 2), "seconds")


asyncio.run(main())