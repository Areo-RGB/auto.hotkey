import sys
import os
import time
import ctypes
from PIL import Image
import numpy as np
import easyocr
import win32clipboard
import win32con
import win32api
import win32event
import winerror
import torch

# Ensure high-DPI awareness
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2) # Per-monitor DPI aware
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

def log_debug(msg):
    try:
        with open(r"c:\Users\paul\Documents\.projects\autohotkey\logs\py_debug.log", "a") as f:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] [OCR] {msg}\n")
    except Exception:
        pass

def preprocess_image(img):
    img_gray = img.convert('L')
    width, height = img_gray.size
    img_resized = img_gray.resize((width * 2, height * 2), Image.Resampling.LANCZOS)
    return img_resized

def group_by_lines(results):
    if not results:
        return ""
        
    results.sort(key=lambda r: r[0][0][1])
    lines = []
    current_line = []
    current_y = None
    line_threshold = 20
    
    for res in results:
        bbox, text, conf = res
        top_left_y = bbox[0][1]
        top_left_x = bbox[0][0]
        
        if current_y is None:
            current_y = top_left_y
            current_line.append((top_left_x, text))
        elif abs(top_left_y - current_y) < line_threshold:
            current_line.append((top_left_x, text))
        else:
            current_line.sort(key=lambda x: x[0])
            lines.append(" ".join([item[1] for item in current_line]))
            current_line = [(top_left_x, text)]
            current_y = top_left_y
            
    if current_line:
        current_line.sort(key=lambda x: x[0])
        lines.append(" ".join([item[1] for item in current_line]))
        
    return "\n".join(lines)

def main():
    # Enforce single instance using a Windows named mutex
    mutex_name = "Global\\PaulOCR_Daemon_Mutex"
    mutex = win32event.CreateMutex(None, False, mutex_name)
    if win32api.GetLastError() == winerror.ERROR_ALREADY_EXISTS:
        log_debug("OCR Daemon already running. Exiting duplicate instance.")
        sys.exit(0)
        
    folder = r"C:\Users\paul\Pictures\Screenshots"
    if not os.path.exists(folder):
        try:
            os.makedirs(folder, exist_ok=True)
        except Exception:
            pass
            
    def get_newest_image():
        try:
            files = [os.path.join(folder, f) for f in os.listdir(folder) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
            if not files:
                return None
            files.sort(key=os.path.getmtime)
            return files[-1]
        except Exception:
            return None

    log_debug("Background OCR Daemon starting up. Loading EasyOCR model...")
    gpu_available = torch.cuda.is_available()
    reader = easyocr.Reader(['en'], gpu=gpu_available)
    log_debug("EasyOCR model successfully loaded into memory! Ready to OCR.")
    
    old_newest = get_newest_image()
    log_debug(f"Initial folder scan newest image: {old_newest}")
    
    while True:
        try:
            newest = get_newest_image()
            if newest and newest != old_newest:
                old_newest = newest
                log_debug(f"New screenshot detected in folder: {newest}")
                
                # Wait up to 1.5 seconds for Snipping Tool to finish writing the file completely
                time.sleep(0.3)
                for _ in range(12):
                    try:
                        with open(newest, 'rb'):
                            pass
                        break
                    except IOError:
                        time.sleep(0.1)
                
                log_debug("Processing image...")
                img = Image.open(newest)
                processed = preprocess_image(img)
                img_np = np.array(processed)
                
                log_debug("Running EasyOCR...")
                start_time = time.time()
                results = reader.readtext(img_np)
                elapsed = time.time() - start_time
                log_debug(f"EasyOCR finished in {elapsed:.3f} seconds.")
                
                final_text = group_by_lines(results)
                if final_text.strip():
                    win32clipboard.OpenClipboard()
                    win32clipboard.EmptyClipboard()
                    win32clipboard.SetClipboardText(final_text, win32clipboard.CF_UNICODETEXT)
                    win32clipboard.CloseClipboard()
                    
                    log_debug(f"OCR successful. Clipboard set to: {repr(final_text)}")
                else:
                    log_debug("Warning: No text detected in image.")
        except Exception as e:
            log_debug(f"Error in OCR Daemon loop: {str(e)}")
            
        time.sleep(0.2)

if __name__ == "__main__":
    main()
