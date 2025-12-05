
# Bird Detection System - Quick Start Guide

## Hardware Setup
- Connect **Arduino** via USB
- Wire **LED** to GPIO 4
- Wire **relay** to GPIO 2
- Connect **webcam** or use Laptop webcam

## Installation Commands
```bash
pip install -r requirements.txt
```

# upload the arduino code into
  1. Go to arduino_listener folder and open the arduino code in arduino ide
  2. compile it 
  3. plug arduino,esp32, stm any microcontroller
  4. make sure to install necessay board package manager in the ide
  5. upload the code


## To test the system from test folder
This test folder is the test dataset where the model was trained from
 
 1. go to folder vs_code and run *'python test_from_folder.py'*
        ```bash
        python test_from_folder.py
        ```
    This will open matplotlib window and you will have to press 'n' so it will randomly pick a new image and display the annotated with respect to the ground truth. When finished, you can press 'q', it will safely exit

    To see the serial monitor, open the arduiono ide 

 2. For live webcam,
        ```bash
        python webcam.py
        ```


