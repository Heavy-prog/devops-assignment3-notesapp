import os
import time
import uuid

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


APP_URL = os.getenv("APP_URL", "http://web:5000")


def create_driver():
    """Create a headless Chrome WebDriver for use inside the selenium container."""
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    return webdriver.Remote(
        command_executor=os.getenv("SELENIUM_REMOTE_URL", "http://selenium:4444/wd/hub"),
        options=options,
    )


def test_home_page_loads():
    """Test 1: Verify the home page loads and shows the expected heading."""
    driver = create_driver()
    try:
        driver.get(APP_URL)
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.TAG_NAME, "h1"))
        )
        heading = driver.find_element(By.TAG_NAME, "h1").text
        assert "Notes App" in heading
        assert "Add Note" in driver.page_source
    finally:
        driver.quit()


def test_add_note_and_verify():
    """Test 2: Verify a user can add a note and see it in the list."""
    driver = create_driver()
    note_text = f"Test note {uuid.uuid4().hex[:8]}"
    try:
        driver.get(APP_URL)
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.ID, "note-input"))
        )

        input_box = driver.find_element(By.ID, "note-input")
        input_box.clear()
        input_box.send_keys(note_text)

        driver.find_element(By.ID, "add-btn").click()

        # Wait for redirect/reload and confirm the note appears
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.ID, "notes-list"))
        )
        # small pause to ensure DOM is settled
        time.sleep(1)
        page = driver.page_source
        assert note_text in page, f"Expected note '{note_text}' to appear on page"
    finally:
        driver.quit()
