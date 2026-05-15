import qrcode

# Use your computer's local IP address - http://192.168.1.5:5000/menu
menu_url = "http://10.140.225.211:5000/menu"

# Generate the QR code
img = qrcode.make(menu_url)

# Save as an image file
img.save("QR for Customer 2.png")
print("QR Code generated successfully!")