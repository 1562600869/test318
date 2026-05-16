def calculate_fibonacci(n):
    if n <= 0:
        return []
    elif n == 1:
        return [0]
    sequence = [0, 1]
    for i in range(2, n):
        next_val = sequence[i-1] + sequence[i-2]
        sequence.append(next_val)
    return sequence

def is_prime(num):
    if num < 2:
        return False
    for i in range(2, int(num ** 0.5) + 1):
        if num % i == 0:
            return False
    return True

class MathUtils:
    def __init__(self):
        self.cache = {}
    
    def factorial(self, x):
        if x in self.cache:
            return self.cache[x]
        if x == 0 or x == 1:
            result = 1
        else:
            result = x * self.factorial(x - 1)
        self.cache[x] = result
        return result

if __name__ == "__main__":
    print(calculate_fibonacci(10))
    print(is_prime(17))
    utils = MathUtils()
    print(utils.factorial(5))
