#!/usr/bin/env python3
"""
Music Analyzer Pro - Qt Edition
Main application entry point
"""

import sys
import os
from pathlib import Path
from PyQt6.QtWidgets import QApplication, QSplashScreen
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPixmap, QPainter, QLinearGradient, QColor, QFont, QPainterPath
from dotenv import load_dotenv

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from app import MusicAnalyzerApp
from utils.logger import setup_logger
from utils.paths import is_ci_environment

# Load environment variables (optional)
try:
    load_dotenv()
except:
    pass  # dotenv is optional

logger = setup_logger(__name__)


class SplashScreen(QSplashScreen):
    """Custom splash screen with gradient background"""
    
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        # Create circular splash pixmap
        diameter = 420
        pixmap = QPixmap(diameter, diameter)
        pixmap.fill(Qt.GlobalColor.transparent)

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Circular gradient badge
        path = QPainterPath()
        path.addEllipse(0, 0, diameter, diameter)
        gradient = QLinearGradient(0, 0, diameter, diameter)
        gradient.setColorAt(0, QColor("#0b1220"))
        gradient.setColorAt(1, QColor("#12243e"))
        painter.fillPath(path, gradient)

        # Inner ring
        ring_color = QColor("#00d4aa")
        ring_color.setAlpha(90)
        painter.setPen(ring_color)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        for r in (diameter-6, diameter-18):
            painter.drawEllipse(3 + (diameter - r)//2, 3 + (diameter - r)//2, r-6, r-6)

        # Logo initials
        painter.setPen(QColor("#00e2b6"))
        font = QFont("Arial", 72, QFont.Weight.Black)
        painter.setFont(font)
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "MP")

        # Small title below
        painter.setPen(QColor("#ffffff"))
        font = QFont("Arial", 16, QFont.Weight.DemiBold)
        painter.setFont(font)
        painter.drawText(0, diameter//2 + 70, diameter, 40, Qt.AlignmentFlag.AlignHCenter, "Music Analyzer Pro")
        painter.end()

        self.setPixmap(pixmap)
        self.show()


def main():
    """Main application entry point"""
    
    # Check if running in CI environment
    if is_ci_environment():
        logger.info("Running in CI environment - skipping GUI initialization")
        # In CI, just verify imports work
        print("CI Mode: Basic import check passed")
        return 0
    
    # Configure Qt application
    QApplication.setApplicationName("Music Pro")
    QApplication.setOrganizationName("MusicPro")
    QApplication.setOrganizationDomain("bluesystemio.com")
    
    # Create application
    app = QApplication(sys.argv)
    app.setStyle("Fusion")  # Modern style
    
    # Show splash screen
    splash = SplashScreen()
    
    # Create main application
    logger.info("Starting Music Pro...")
    main_app = MusicAnalyzerApp()
    
    # Close splash and show main window
    QTimer.singleShot(2000, lambda: (
        splash.close(),
        main_app.show()
    ))
    
    # Run application
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
