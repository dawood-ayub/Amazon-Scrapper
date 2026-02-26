import csv
import json
import time
from seleniumbase import Driver 
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.by import By
from bs4 import BeautifulSoup

def scroll_page(driver: Driver):
    """Scroll the page to load all products."""
    last_height = driver.execute_script("return document.body.scrollHeight")
    while True:
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2)  # Wait for the page to load
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            break
        last_height = new_height

def scrape_amazon(driver: Driver, json_file: str):
    products = []
    page_number = 1

    while True:
        print(f"Scraping page {page_number}...")

        # Scroll the page to load all products
        scroll_page(driver)

        soup = BeautifulSoup(driver.page_source, "html.parser")
        page_products = []

        # Standard product listings
        for item in soup.find_all("div", {"role": "listitem", "data-asin": True}):
            asin = item.get("data-asin", "N/A")
            title_tag = item.select_one("h2 span")
            title = title_tag.text.strip() if title_tag else "N/A"
            price_tag = item.select_one(".a-price .a-offscreen") or item.select_one(".a-spacing-top-mini .a-color-base")
            price = price_tag.text.strip() if price_tag else "N/A"
            img_tag = item.select_one(".s-image")
            img_link = img_tag["src"] if img_tag else "N/A"
            
            product_data = {"title": title, "asin": asin, "price": price, "image": img_link}
            page_products.append(product_data)
            products.append(product_data)

        # Alternative div format
        for grid_item in soup.find_all("div", id="gridItemRoot"):
            asin_tag = grid_item.select_one(".p13n-sc-uncoverable-faceout")
            asin = asin_tag["id"] if asin_tag else "N/A"
            title_tag = grid_item.select_one("._cDEzb_p13n-sc-css-line-clamp-3_g3dy1")
            title = title_tag.text.strip() if title_tag else "N/A"
            price_tag = grid_item.select_one("._cDEzb_p13n-sc-price_3mJ9Z")
            price = price_tag.text.strip() if price_tag else "N/A"
            img_tag = grid_item.select_one(".a-dynamic-image")
            img_link = img_tag["src"] if img_tag else "N/A"
            
            product_data = {"title": title, "asin": asin, "price": price, "image": img_link}
            page_products.append(product_data)
            products.append(product_data)

        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(products, f, indent=4, ensure_ascii=False)
        
        print(f"Saved {len(page_products)} products from page {page_number}...")

        # Check for the next page button
        next_button = driver.find_elements(By.CSS_SELECTOR, "a.s-pagination-next")
        if not next_button:
            next_button = driver.find_elements(By.CSS_SELECTOR, "li.a-last a")
        
        if next_button:
            next_button[0].click()
            time.sleep(5)  # Wait for the next page to load
            page_number += 1
        else:
            print("No more pages. Stopping...")
            break
    
    return products, page_number

def check_captcha(driver: Driver):
    if "captcha" in driver.page_source.lower():
        print("CAPTCHA detected. Reloading...")
        driver.refresh()
        time.sleep(3)
        return True
    return False

def accept_cookies(driver: Driver):
    try:
        accept_button = driver.find_element(By.ID, "sp-cc-accept")
        driver.execute_script("arguments[0].click();", accept_button) 
        print("Accepted cookies.")
        time.sleep(2)
    except Exception as e:
        print(f"No cookie prompt found or error clicking: {e}")

category_flag = int(input("Do you want to search by category or keyword? Press 1 for category, 2 for keyword: ")) == 1

if category_flag:
    search_url = input("Enter the category URL: ")
    driver = Driver(undetectable=True)
    driver.get(search_url)
    time.sleep(3)
    json_file = "amazon.json"
    check_captcha(driver)
    accept_cookies(driver)
    products, page_number = scrape_amazon(driver, json_file)

    csv_file = "amazon.csv"
    with open(csv_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["title", "asin", "price", "image"])
        writer.writeheader()
        writer.writerows(products)
    driver.quit()
    print(f"Scraped {len(products)} products across {page_number} pages!")
    print(f"Final data saved to '{csv_file}' and '{json_file}'")
else:
    search_term = input("Enter search term: ")
    driver = Driver(undetectable=True)
    driver.get("https://www.amazon.de/")
    time.sleep(3)
    check_captcha(driver)
    accept_cookies(driver)
    search_box = driver.find_element(By.ID, "twotabsearchtextbox")
    search_box.send_keys(search_term)
    search_box.send_keys(Keys.RETURN)
    time.sleep(3)
    json_file = f"amazon_{search_term}.json"
    products, page_number = scrape_amazon(driver, json_file)
    csv_file = f"amazon_{search_term}.csv"
    with open(csv_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["title", "asin", "price", "image"])
        writer.writeheader()
        writer.writerows(products)
    driver.quit()
    print(f"Scraped {len(products)} products across {page_number} pages!")
    print(f"Final data saved to '{csv_file}' and '{json_file}'")