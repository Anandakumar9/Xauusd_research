"""
MAATS Gold Research Engine - Main Pipeline Runner
Orchestrates the complete research workflow as per spec

TASK GRAPH:
1. fetch_data
2. tag_sessions
3. extract_features
4. propose_zones
5. forward_test
6. compute_statistics
7. visualize (optional)
8. export / save artifacts
"""

import os
import sys
from datetime import datetime
from typing import Optional

# Add engine to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd

from engine.data.connect import mt5_connect, mt5_disconnect
from engine.data.fetch import fetch_xauusd_m15_3y, fetch_latest_candles
from engine.data.session_classifier import classify_sessions
from engine.features.extractor import extract_all_features, add_features_to_dataframe
from engine.zone_agent.zone_proposal import ZoneAgent, ZoneProposalExtended
from engine.stats.forward_test import ForwardTester, TradeResult
from engine.stats.statistics import compute_statistics, results_to_dataframe
from engine.api.export import save_artifacts, export_report


class MAATSPipeline:
    """
    Main research pipeline orchestrator.
    
    Executes the complete research workflow:
    1. Fetch historical data from MT5
    2. Tag trading sessions
    3. Extract technical features
    4. Propose trading zones
    5. Forward test zones
    6. Compute statistics
    7. Visualize results
    8. Export artifacts
    """
    
    def __init__(
        self,
        symbol: str = "XAUUSDm",
        output_dir: str = None
    ):
        """
        Initialize pipeline.
        
        Args:
            symbol: MT5 symbol (default: XAUUSDm for Exness)
            output_dir: Output directory for artifacts
        """
        self.symbol = symbol
        self.output_dir = output_dir or os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "data"
        )
        
        # Pipeline state
        self.df: pd.DataFrame = None
        self.features = None
        self.zones: list = []
        self.results: list = []
        self.statistics = None
        
        # Components
        self.zone_agent = ZoneAgent(min_confluence=2)
        self.forward_tester = ForwardTester()
    
    def run(
        self,
        interactive: bool = True,
        login: int = None,
        password: str = None,
        server: str = None,
        visualize: bool = True,
        export: bool = True
    ) -> dict:
        """
        Run the complete research pipeline.
        
        Args:
            interactive: Prompt for MT5 credentials
            login: MT5 login (optional)
            password: MT5 password (optional)
            server: MT5 server (optional)
            visualize: Generate visualizations
            export: Export artifacts
        
        Returns:
            Dictionary with pipeline results
        """
        print("\n" + "="*60)
        print("🚀 MAATS GOLD RESEARCH ENGINE")
        print("="*60)
        
        try:
            # Step 1: Connect to MT5 and fetch data
            print("\n📡 Step 1: Fetching Data")
            print("-"*40)
            mt5_connect(login=login, password=password, server=server, interactive=interactive)
            self.df = fetch_xauusd_m15_3y(self.symbol)
            
            # Step 2: Tag sessions
            print("\n🏷️ Step 2: Tagging Sessions")
            print("-"*40)
            self.df = classify_sessions(self.df)
            
            # Step 3: Extract features
            print("\n🔬 Step 3: Extracting Features")
            print("-"*40)
            self.features = extract_all_features(self.df)
            self.df = add_features_to_dataframe(self.df, self.features)
            
            # Step 4: Propose zones (simulate at regular intervals)
            print("\n🎯 Step 4: Proposing Zones")
            print("-"*40)
            self._propose_zones_historical()
            
            # Step 5: Forward test
            print("\n⏩ Step 5: Forward Testing")
            print("-"*40)
            self._forward_test_zones()
            
            # Step 6: Compute statistics
            print("\n📊 Step 6: Computing Statistics")
            print("-"*40)
            self.statistics = compute_statistics(self.results)
            self.statistics.print_report()
            
            # Step 7: Visualize (optional)
            if visualize:
                print("\n📈 Step 7: Generating Visualizations")
                print("-"*40)
                self._generate_visualizations()
            
            # Step 8: Export artifacts
            if export:
                print("\n💾 Step 8: Exporting Artifacts")
                print("-"*40)
                self._export_artifacts()
            
            print("\n" + "="*60)
            print("✅ PIPELINE COMPLETE")
            print("="*60)
            
            return {
                'df': self.df,
                'features': self.features,
                'zones': self.zones,
                'results': self.results,
                'statistics': self.statistics
            }
            
        finally:
            mt5_disconnect()
    
    def _propose_zones_historical(self, interval_candles: int = 4):
        """
        Propose zones at regular intervals through historical data.
        
        This simulates what would happen in live trading where
        zones are recomputed every 15 minutes.
        """
        self.zones = []
        zone_indices = []
        
        # Start after we have enough data for feature extraction
        start_idx = 200
        
        # Propose zones every N candles
        for i in range(start_idx, len(self.df) - 50, interval_candles):
            # Get last 200 candles at this point
            window = self.df.iloc[i-200:i].copy()
            
            # Propose zones
            proposals = self.zone_agent.propose_zones(window)
            
            for p in proposals:
                self.zones.append({
                    **p.to_basic(),
                    'index': i,
                    'time': self.df.index[i],
                    'session': p.session,
                    'atr_regime': p.atr_regime,
                    'confluence_factors': p.confluence_factors,
                    'confluence_score': p.confluence_score
                })
                zone_indices.append(i)
        
        print(f"   Proposed {len(self.zones)} zones across {len(self.df)} candles")
    
    def _forward_test_zones(self):
        """Forward test all proposed zones."""
        self.results = []
        
        for zone in self.zones:
            idx = zone['index']
            result = self.forward_tester.test_zone(zone, self.df, idx)
            self.results.append(result)
        
        # Count outcomes
        outcomes = {}
        for r in self.results:
            outcome = r.outcome.value
            outcomes[outcome] = outcomes.get(outcome, 0) + 1
        
        print(f"   Tested {len(self.results)} zones")
        for outcome, count in outcomes.items():
            print(f"   - {outcome}: {count}")
    
    def _generate_visualizations(self):
        """Generate research visualizations."""
        try:
            from engine.viz.charts import (
                plot_session_performance,
                plot_equity_curve,
                plot_confluence_heatmap
            )
            
            viz_dir = os.path.join(self.output_dir, "visualizations")
            os.makedirs(viz_dir, exist_ok=True)
            
            # Session performance
            if self.statistics.session_breakdown:
                plot_session_performance(
                    self.statistics.session_breakdown,
                    save_path=os.path.join(viz_dir, "session_performance.png")
                )
            
            # Equity curve
            results_dict = [r.to_dict() for r in self.results]
            plot_equity_curve(
                results_dict,
                save_path=os.path.join(viz_dir, "equity_curve.png")
            )
            
            # Confluence heatmap
            if self.statistics.confluence_breakdown:
                plot_confluence_heatmap(
                    self.statistics.confluence_breakdown,
                    save_path=os.path.join(viz_dir, "confluence_heatmap.png")
                )
            
            print(f"   Visualizations saved to {viz_dir}")
            
        except ImportError as e:
            print(f"   ⚠️ Could not generate visualizations: {e}")
    
    def _export_artifacts(self):
        """Export all research artifacts."""
        os.makedirs(self.output_dir, exist_ok=True)
        
        # Convert results to dicts
        results_dict = [r.to_dict() for r in self.results]
        stats_dict = self.statistics.to_dict()
        
        # Save all artifacts
        save_artifacts(
            output_dir=self.output_dir,
            df=self.df,
            zones=self.zones,
            results=results_dict,
            statistics=stats_dict
        )
        
        # Export reports
        report_dir = os.path.join(self.output_dir, "reports")
        os.makedirs(report_dir, exist_ok=True)
        
        export_report(
            stats_dict,
            results_dict,
            os.path.join(report_dir, "report.html"),
            format='html'
        )
        
        export_report(
            stats_dict,
            results_dict,
            os.path.join(report_dir, "report.md"),
            format='md'
        )


def main():
    """Main entry point."""
    pipeline = MAATSPipeline()
    results = pipeline.run(interactive=True, visualize=True, export=True)
    return results


if __name__ == "__main__":
    main()
