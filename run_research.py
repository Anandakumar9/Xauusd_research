"""
MAATS Gold Research Engine - Quick Start Script

This script provides a simple way to run the research pipeline.
"""

import os
import sys

# Add project root to path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

from engine.pipeline import MAATSPipeline


def run_research(
    login: int = None,
    password: str = None,
    server: str = None
):
    """
    Run the MAATS Gold research pipeline.
    
    If credentials are not provided, you will be prompted to enter them.
    
    Example:
        python run_research.py
        
    Or with credentials:
        from run_research import run_research
        run_research(login=12345678, password="your_pass", server="Exness-MT5Real")
    """
    pipeline = MAATSPipeline(
        symbol="XAUUSDc",  # Exness symbol for Gold
        output_dir=os.path.join(project_root, "data")
    )
    
    results = pipeline.run(
        interactive=(login is None),
        login=login,
        password=password,
        server=server,
        visualize=True,
        export=True
    )
    
    return results


if __name__ == "__main__":
    run_research()
