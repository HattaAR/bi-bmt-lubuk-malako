"""Decode the supplied home-motion reference using the native Chrome decoder."""
from pathlib import Path
import inspect_polish_reference as inspector

inspector.VIDEO=Path(r'C:\Users\IdeaPad Gaming 3\Downloads\animasi.mp4')

if __name__=='__main__':
    inspector.driver.check=inspector.check
    inspector.driver.main()
