import requests

url = 'https://www.washingtonpost.com/'

try:
    # Send a GET request to the URL
    print("requesting url")
    response = requests.get(url)

    # Check for a successful response (status code 200)
    print("waiting for status")
    response.raise_for_status()

    # The HTML content is stored in the .text attribute
    html_layout = response.text

    # You can now print the entire HTML layout
    print(html_layout)

    # Optionally, save it to a file
    with open('website_layout.html', 'w', encoding='utf-8') as f:
        f.write(html_layout)
    print("\nHTML saved to website_layout.html")

except requests.exceptions.RequestException as e:
    print(f"An error occurred: {e}")