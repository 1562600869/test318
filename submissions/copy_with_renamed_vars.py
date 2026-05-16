def compute_fib(limit):
    if limit <= 0:
        return []
    elif limit == 1:
        return [0]
    fib_list = [0, 1]
    for idx in range(2, limit):
        next_num = fib_list[idx-1] + fib_list[idx-2]
        fib_list.append(next_num)
    return fib_list

def check_prime(number):
    if number < 2:
        return False
    for k in range(2, int(number ** 0.5) + 1):
        if number % k == 0:
            return False
    return True

class MathOperations:
    def __init__(self):
        self.memo = {}
    
    def compute_factorial(self, val):
        if val in self.memo:
            return self.memo[val]
        if val == 0 or val == 1:
            output = 1
        else:
            output = val * self.compute_factorial(val - 1)
        self.memo[val] = output
        return output

if __name__ == "__main__":
    print(compute_fib(10))
    print(check_prime(17))
    ops = MathOperations()
    print(ops.compute_factorial(5))
