import asyncio
import sys
from qasync import QEventLoop
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from gui.splash_screen import show_splash_screen

async def main():
    app = QApplication(sys.argv)
    
    # Show splash screen immediately
    splash = show_splash_screen()
    app.processEvents()
    
    # Optimize Qt for high-performance rendering (after app creation)
    try:
        app.setAttribute(Qt.AA_DontCreateNativeWidgetSiblings, True)  # Reduce widget overhead
        # Skip deprecated high DPI setting
    except:
        pass  # Some attributes may not be available on all Qt versions
    
    loop = QEventLoop(app)
    asyncio.set_event_loop(loop)

    # Import and initialize controller while splash is showing
    from gui.infar_track_vision.infar_track_vision_controller_optimized import InfarTrackVisionControllerOptimized
    controller = InfarTrackVisionControllerOptimized()
    
    # Close splash screen after controller is ready
    splash.close()
    app.processEvents()
    
    # Show main window
    controller.show_window()
    await controller.async_init()

    with loop:
        loop.run_forever()

if __name__ == '__main__':
    asyncio.run(main())
