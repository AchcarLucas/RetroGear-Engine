# RetroGear - Engine

### Preview
![My GIF](preview/preview.gif)

### Pixel Art Assets
This project includes the following pixel art assets:

- `assets/board.png` — final image of the `board` object
- `assets/raw/board.pxo` — editable RAW file for Pixelorama

#### Pixel Art Gallery
![Board Pixel Art](assets/board.png)

- Recommended software: Pixelorama v1.1.10
- Editable RAW files are available in `assets/raw`
- Edit the `.pxo` files directly with Pixelorama and save your changes in the same directory

### Configuration and Installation

1) Create the venv

```
python3 -m venv .venv
```

2) Activate the venv

```
source .venv/bin/activate
```

3) Install requirements

```
pip install -r requirements.txt
```

4) Copy example settings

```
cp .env.example .env
```

### Run RetroGear - Engine

```
python3 -m src.main
```