#!/usr/bin/env python3
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from app import create_app
app = create_app()
app.run(host='0.0.0.0', port=5000, debug=False)
