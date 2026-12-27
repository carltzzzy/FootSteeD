import os
from classes.app import FootstepApp

if __name__ == "__main__":
    # look for the model files and the logo in the folder of main.py
    project_folder = os.path.dirname(os.path.abspath(__file__))
    os.chdir(project_folder)
    footstep_app = FootstepApp()
    footstep_app.run()
