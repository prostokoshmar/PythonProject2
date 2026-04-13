import pandas as pd
import matplotlib.pyplot as plt

# Load data from the text file (assuming space or tab-separated, no header)
data = pd.read_csv("VV.txt", sep='\s+', header=None)

# Assign columns
x = data[0]
y = 1000*data[1]

# Find the index where x == 0 (assuming only one such point)
zero_index = x[x == 0].index[0]

# Split data at x == 0
x_contract = x[:zero_index]
y_contract = y[:zero_index]
x_zero = x[zero_index:zero_index+1]
y_zero = y[zero_index:zero_index+1]
x_retract = -x[zero_index+1:]
y_retract = y[zero_index+1:]

# Create the plot
plt.figure(figsize=(8, 5))

plt.plot(x_contract, y_contract, marker='o', linestyle='-', color='blue', label='Compression')
plt.plot(x_retract, y_retract, marker='x', linestyle='--', color='red', label='Tension')
plt.scatter(x_zero, y_zero, color='green', s=80, label='Init')

# Label axes and title
plt.xlabel('Voltage (V)')
plt.ylabel('Voltage (mV)')

plt.grid(True)
plt.legend()

# Show the plot
plt.tight_layout()
plt.show()