import os

WORK_DIR_IMAGES = 'extracted_images'
WORK_DIR_PAGES = 'extracted_pages'
os.makedirs(WORK_DIR_IMAGES, exist_ok=True)
os.makedirs(WORK_DIR_PAGES, exist_ok=True)

PDF_INPUT_DIR = 'input'
PDF_DPI = 500