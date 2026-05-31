# RetroGear - Engine

### Preview
![My GIF](preview/preview.gif)

### Pixel Art Assets
This project includes the following pixel art assets:

- `assets/board.png` — final image of the `board` object
- `assets/raw/board.pxo` — editable RAW file for Pixelorama

#### Objects Pixel Art Gallery


![Sign Pixel Art](assets/sign.png)
![Stone Pixel Art](assets/stone.png)
![Tree Model 1 Pixel Art](assets/tree_model_1.png)
![Glass Model 1 Pixel Art](assets/glass_model_1.png)
![Cactu Pixel Art](assets/cactu.png)

#### Landscape Pixel Art Gallery

![Landscape Model 1 Pixel Art](assets/landscape_1.png)
![Landscape Model 2 Pixel Art](assets/landscape_2.png)

- Recommended software: Pixelorama v1.1.10
- Editable RAW files are available in `assets/raw`
- Edit the `.pxo` files directly with Pixelorama and export the final images (`.png`) to the parent folder of `raw` (`assets`)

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