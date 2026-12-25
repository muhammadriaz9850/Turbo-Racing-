# Turbo Racing 3D

Python + Ursina arcade racer: 3 laps, 3 AI opponents.

## Install and run (Windows)
    cd turbo_racing
    py -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python main.py

## Controls
W accelerate, S reverse, A/D steer, Space brake, Shift nitro, Esc pause.

## Code map (game/)
| File | Role |
|---|---|
| car.py | `Car` (abstract): physics, collisions, lap progress, model |
| player_car.py / ai_car.py | `PlayerCar`, `AICar`: each overrides `read_controls()` |
| track.py | `RaceTrack` |
| race_manager.py | `RaceManager` |
| camera.py | `CameraController` |
| nitro.py | `NitroSystem` |
| hud.py | `HUD` |
| game_manager.py | `GameManager`: screens and state |
| mesh_builder.py, ui.py, config.py | models, widgets, tuning |

OOP: inheritance and polymorphism through `Car.read_controls`, abstraction via `ABC`,
encapsulation in `NitroSystem` and `Car` (private state, read-only properties).

All 3D models are generated in code, so no asset files are needed.
