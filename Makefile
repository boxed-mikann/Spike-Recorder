# Compiler settings
CXX = g++
CXXFLAGS = -g -Wall -std=gnu++11 -MMD -MP

INCLUDE_DIRS = \
    -I./support/SDL2/include/SDL2 \
    -I./support/SDL2Image/include/SDL2 \
    -I./support \
    -I./support/curl/include \
    -I./src \
    -I./src/libraries \
    -I./src/engine \
    -I./src/engine/firmware \
    -I./src/widgets

# Library paths and flags
LIB_DIRS = \
    -L./support/SDL2/lib \
    -L./support/SDL2Image/lib \
    -L./C/msys64/mingw32/lib \
    -L./support

LIBS = \
    -lmingw32 \
    -lSDL2main \
    -lSDL2 \
    -lSDL2_image \
    -mwindows \
    -luser32 \
    -lgdi32 \
    -lwinmm \
    -lsetupapi \
    -ldxguid \
    -lopengl32 \
    -lglu32 \
    -lcomdlg32 \
    -lhid \
    -lhidapi \
    -lBSL430 \
    -lbass \
    -llibcurl \
    -lws2_32

# C++ source files
CPP_SRCS = \
    ./src/main.cpp \
    ./src/AnalysisAudioView.cpp \
    ./src/AnalysisPlots.cpp \
    ./src/AnalysisTrainList.cpp \
    ./src/AnalysisView.cpp \
    ./src/AudioView.cpp \
    ./src/CalibrationWindow.cpp \
    ./src/ColorDropDownList.cpp \
    ./src/ConfigView.cpp \
    ./src/DropDownList.cpp \
    ./src/FFTView.cpp \
    ./src/FirmwareUpdateView.cpp \
    ./src/Game.cpp \
    ./src/Log.cpp \
    ./src/MainView.cpp \
    ./src/RecordingBar.cpp \
    ./src/ThresholdPanel.cpp \
    ./src/defaults/DefaultConfig.cpp \
    ./src/engine/AnalysisManager.cpp \
    ./src/engine/ArduinoSerial.cpp \
    ./src/engine/AudioInputConfig.cpp \
    ./src/engine/BASSErrors.cpp \
    ./src/engine/EkgBackend.cpp \
    ./src/engine/FFTBackend.cpp \
    ./src/engine/FileReadUtil.cpp \
    ./src/engine/FileRecorder.cpp \
    ./src/engine/WavTxtRecorder.cpp \
    ./src/engine/FilterBase.cpp \
    ./src/engine/HIDUsbManager.cpp \
    ./src/engine/HighPassFilter.cpp \
    ./src/engine/LowPassFilter.cpp \
    ./src/engine/NotchFilter.cpp \
    ./src/engine/Player.cpp \
    ./src/engine/RecordingManager.cpp \
    ./src/engine/SpikeAnalysis.cpp \
    ./src/engine/SpikeSorter.cpp \
    ./src/engine/firmware/BSLFirmwareUpdater.cpp \
    ./src/engine/firmware/BYBFirmwareVO.cpp \
    ./src/engine/firmware/FirmwareUpdater.cpp \
    ./src/engine/firmware/BYBBootloaderController.cpp \
    ./src/libraries/tinyxml2.cpp \
    ./src/native/PathsWin.cpp \
    ./src/native/SerialPortsScanWin.cpp \
    ./src/widgets/Application.cpp \
    ./src/widgets/BitmapFontGL.cpp \
    ./src/widgets/BoxLayout.cpp \
    ./src/widgets/DropDownList.cpp \
    ./src/widgets/ErrorBox.cpp \
    ./src/widgets/native/FileDialogWin.cpp \
    ./src/widgets/HorizontalColorPicker.cpp \
    ./src/widgets/HorizontalNumberPicker.cpp \
    ./src/widgets/Label.cpp \
    ./src/widgets/LayoutItem.cpp \
    ./src/widgets/LoadTexture.cpp \
    ./src/widgets/Painter.cpp \
    ./src/widgets/Plot.cpp \
    ./src/widgets/PushButton.cpp \
    ./src/widgets/RangeSelector.cpp \
    ./src/widgets/ScrollBar.cpp \
    ./src/widgets/SwitchLayout.cpp \
    ./src/widgets/TabBar.cpp \
    ./src/widgets/TextInput.cpp \
    ./src/widgets/TextureGL.cpp \
    ./src/widgets/ToolTip.cpp \
    ./src/widgets/TouchDropDownList.cpp \
    ./src/widgets/Widget.cpp \
    ./support/CRC.cpp

# C source files
C_SRCS = \
    ./support/GLee.c

# Object files
CPP_OBJS = $(CPP_SRCS:.cpp=.o)
C_OBJS = $(C_SRCS:.c=.o)
OBJS = $(CPP_OBJS) $(C_OBJS)

# Automatically generated dependency files
DEPS = $(OBJS:.o=.d)

# Target executable
TARGET = ./win/build/SpikeRecorder.exe

# Default target
all: $(TARGET)

# Link executable
$(TARGET): $(OBJS)
	$(CXX) $(CXXFLAGS) $(INCLUDE_DIRS) -o $@ $(OBJS) $(LIB_DIRS) $(LIBS) -static-libstdc++ -static-libgcc

# Compile C++ source
%.o: %.cpp
	$(CXX) $(CXXFLAGS) $(INCLUDE_DIRS) -c $< -o $@

# Compile C source
# GLee.c is compiled with g++ to preserve the behavior of the original build.
%.o: %.c
	$(CXX) $(CXXFLAGS) $(INCLUDE_DIRS) -c $< -o $@

# Include automatically generated header dependencies
-include $(DEPS)

# Remove only generated files.
# Source and header files are never deleted.
clean:
	rm -f $(OBJS) $(DEPS) $(TARGET)

.PHONY: all clean