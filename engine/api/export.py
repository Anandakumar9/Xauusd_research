"""
Export Module
Save and load research artifacts
"""

import os
import json
import pickle
from datetime import datetime
from typing import Dict, List, Any, Optional
import pandas as pd


def save_artifacts(
    output_dir: str,
    df: pd.DataFrame = None,
    zones: List[Dict] = None,
    results: List[Dict] = None,
    statistics: Dict = None,
    prefix: str = "maats"
) -> Dict[str, str]:
    """
    Save all research artifacts to disk.
    
    Args:
        output_dir: Output directory path
        df: Price DataFrame
        zones: Zone proposals
        results: Forward test results
        statistics: Statistics report
        prefix: File name prefix
    
    Returns:
        Dictionary of saved file paths
    """
    os.makedirs(output_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    saved_paths = {}
    
    # Save price data
    if df is not None:
        parquet_path = os.path.join(output_dir, f"{prefix}_data_{timestamp}.parquet")
        csv_path = os.path.join(output_dir, f"{prefix}_data_{timestamp}.csv")
        
        df.to_parquet(parquet_path)
        df.to_csv(csv_path)
        
        saved_paths['data_parquet'] = parquet_path
        saved_paths['data_csv'] = csv_path
        print(f"📦 Data saved: {parquet_path}")
    
    # Save zones
    if zones is not None:
        zones_path = os.path.join(output_dir, f"{prefix}_zones_{timestamp}.json")
        with open(zones_path, 'w') as f:
            json.dump(zones, f, indent=2, default=str)
        saved_paths['zones'] = zones_path
        print(f"📦 Zones saved: {zones_path}")
    
    # Save results
    if results is not None:
        results_path = os.path.join(output_dir, f"{prefix}_results_{timestamp}.json")
        results_csv = os.path.join(output_dir, f"{prefix}_results_{timestamp}.csv")
        
        with open(results_path, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        
        pd.DataFrame(results).to_csv(results_csv, index=False)
        
        saved_paths['results_json'] = results_path
        saved_paths['results_csv'] = results_csv
        print(f"📦 Results saved: {results_path}")
    
    # Save statistics
    if statistics is not None:
        stats_path = os.path.join(output_dir, f"{prefix}_statistics_{timestamp}.json")
        with open(stats_path, 'w') as f:
            json.dump(statistics, f, indent=2, default=str)
        saved_paths['statistics'] = stats_path
        print(f"📦 Statistics saved: {stats_path}")
    
    # Save manifest
    manifest = {
        'timestamp': timestamp,
        'files': saved_paths,
        'version': '0.1.0'
    }
    manifest_path = os.path.join(output_dir, f"{prefix}_manifest_{timestamp}.json")
    with open(manifest_path, 'w') as f:
        json.dump(manifest, f, indent=2)
    
    print(f"\n✅ All artifacts saved to: {output_dir}")
    
    return saved_paths


def load_artifacts(
    manifest_path: str
) -> Dict[str, Any]:
    """
    Load research artifacts from manifest.
    
    Args:
        manifest_path: Path to manifest JSON file
    
    Returns:
        Dictionary with loaded artifacts
    """
    with open(manifest_path, 'r') as f:
        manifest = json.load(f)
    
    artifacts = {'manifest': manifest}
    files = manifest.get('files', {})
    output_dir = os.path.dirname(manifest_path)
    
    # Load data
    if 'data_parquet' in files:
        artifacts['df'] = pd.read_parquet(files['data_parquet'])
        print(f"📂 Data loaded: {len(artifacts['df'])} rows")
    
    # Load zones
    if 'zones' in files:
        with open(files['zones'], 'r') as f:
            artifacts['zones'] = json.load(f)
        print(f"📂 Zones loaded: {len(artifacts['zones'])} zones")
    
    # Load results
    if 'results_json' in files:
        with open(files['results_json'], 'r') as f:
            artifacts['results'] = json.load(f)
        print(f"📂 Results loaded: {len(artifacts['results'])} trades")
    
    # Load statistics
    if 'statistics' in files:
        with open(files['statistics'], 'r') as f:
            artifacts['statistics'] = json.load(f)
        print(f"📂 Statistics loaded")
    
    return artifacts


def export_report(
    statistics: Dict,
    results: List[Dict],
    output_path: str,
    format: str = 'html'
) -> str:
    """
    Export a formatted research report.
    
    Args:
        statistics: Statistics dictionary
        results: Forward test results
        output_path: Output file path
        format: Output format ('html', 'md', 'txt')
    
    Returns:
        Path to saved report
    """
    if format == 'html':
        report = _generate_html_report(statistics, results)
    elif format == 'md':
        report = _generate_markdown_report(statistics, results)
    else:
        report = _generate_text_report(statistics, results)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"📄 Report exported: {output_path}")
    return output_path


def _generate_html_report(statistics: Dict, results: List[Dict]) -> str:
    """Generate HTML report."""
    html = """
<!DOCTYPE html>
<html>
<head>
    <title>MAATS Gold Research Report</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; }
        h1 { color: #2c3e50; border-bottom: 3px solid #f39c12; padding-bottom: 10px; }
        h2 { color: #34495e; margin-top: 30px; }
        .metric { display: inline-block; padding: 15px 25px; margin: 10px; background: #ecf0f1; border-radius: 8px; }
        .metric-value { font-size: 28px; font-weight: bold; color: #2980b9; }
        .metric-label { font-size: 12px; color: #7f8c8d; text-transform: uppercase; }
        .positive { color: #27ae60; }
        .negative { color: #e74c3c; }
        table { width: 100%; border-collapse: collapse; margin-top: 20px; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background: #34495e; color: white; }
        tr:hover { background: #f5f5f5; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🏆 MAATS Gold Research Report</h1>
        <p>Generated: """ + datetime.now().strftime("%Y-%m-%d %H:%M:%S") + """</p>
        
        <h2>📊 Overall Performance</h2>
        <div class="metrics">
            <div class="metric">
                <div class="metric-value">""" + str(statistics.get('total_trades', 0)) + """</div>
                <div class="metric-label">Total Trades</div>
            </div>
            <div class="metric">
                <div class="metric-value """ + ('positive' if statistics.get('win_rate', 0) > 0.5 else 'negative') + """">
                    """ + f"{statistics.get('win_rate', 0)*100:.1f}%" + """
                </div>
                <div class="metric-label">Win Rate</div>
            </div>
            <div class="metric">
                <div class="metric-value """ + ('positive' if statistics.get('expectancy_ev', 0) > 0 else 'negative') + """">
                    """ + f"{statistics.get('expectancy_ev', 0):.2f}R" + """
                </div>
                <div class="metric-label">Expectancy (EV)</div>
            </div>
        </div>
        
        <h2>🎯 Outcome Breakdown</h2>
        <table>
            <tr><th>Outcome</th><th>Count</th><th>Rate</th></tr>
            <tr><td>TP1 Hit</td><td>""" + str(statistics.get('tp1_hits', 0)) + """</td><td>""" + f"{statistics.get('tp1_rate', 0)*100:.1f}%" + """</td></tr>
            <tr><td>TP2 Hit</td><td>""" + str(statistics.get('tp2_hits', 0)) + """</td><td>""" + f"{statistics.get('tp2_rate', 0)*100:.1f}%" + """</td></tr>
            <tr><td>SL Hit</td><td>""" + str(statistics.get('sl_hits', 0)) + """</td><td>""" + f"{statistics.get('sl_rate', 0)*100:.1f}%" + """</td></tr>
        </table>
        
        <h2>🌍 Session Performance</h2>
        <table>
            <tr><th>Session</th><th>Trades</th><th>Win Rate</th><th>EV (R)</th></tr>
"""
    
    for session, stats in statistics.get('session_breakdown', {}).items():
        html += f"""
            <tr>
                <td>{session}</td>
                <td>{stats.get('count', 0)}</td>
                <td>{stats.get('win_rate', 0)*100:.1f}%</td>
                <td class="{'positive' if stats.get('ev', 0) > 0 else 'negative'}">{stats.get('ev', 0):.2f}R</td>
            </tr>
"""
    
    html += """
        </table>
    </div>
</body>
</html>
"""
    return html


def _generate_markdown_report(statistics: Dict, results: List[Dict]) -> str:
    """Generate Markdown report."""
    md = f"""# MAATS Gold Research Report

Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

## 📊 Overall Performance

| Metric | Value |
|--------|-------|
| Total Trades | {statistics.get('total_trades', 0)} |
| Win Rate | {statistics.get('win_rate', 0)*100:.1f}% |
| Expectancy (EV) | {statistics.get('expectancy_ev', 0):.2f}R |
| TP1 Rate | {statistics.get('tp1_rate', 0)*100:.1f}% |
| TP2 Rate | {statistics.get('tp2_rate', 0)*100:.1f}% |
| SL Rate | {statistics.get('sl_rate', 0)*100:.1f}% |

## 🌍 Session Breakdown

| Session | Trades | Win Rate | EV (R) |
|---------|--------|----------|--------|
"""
    
    for session, stats in statistics.get('session_breakdown', {}).items():
        md += f"| {session} | {stats.get('count', 0)} | {stats.get('win_rate', 0)*100:.1f}% | {stats.get('ev', 0):.2f}R |\n"
    
    md += f"""

## 📈 ATR Regime Breakdown

| Regime | Trades | Win Rate | EV (R) |
|--------|--------|----------|--------|
"""
    
    for regime, stats in statistics.get('atr_regime_breakdown', {}).items():
        md += f"| {regime} | {stats.get('count', 0)} | {stats.get('win_rate', 0)*100:.1f}% | {stats.get('ev', 0):.2f}R |\n"
    
    return md


def _generate_text_report(statistics: Dict, results: List[Dict]) -> str:
    """Generate plain text report."""
    txt = f"""
================================================================================
                        MAATS GOLD RESEARCH REPORT
================================================================================

Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

--------------------------------------------------------------------------------
OVERALL PERFORMANCE
--------------------------------------------------------------------------------

Total Trades:     {statistics.get('total_trades', 0)}
Win Rate:         {statistics.get('win_rate', 0)*100:.1f}%
Expectancy (EV):  {statistics.get('expectancy_ev', 0):.2f}R

TP1 Hits: {statistics.get('tp1_hits', 0)} ({statistics.get('tp1_rate', 0)*100:.1f}%)
TP2 Hits: {statistics.get('tp2_hits', 0)} ({statistics.get('tp2_rate', 0)*100:.1f}%)
SL Hits:  {statistics.get('sl_hits', 0)} ({statistics.get('sl_rate', 0)*100:.1f}%)

--------------------------------------------------------------------------------
SESSION BREAKDOWN
--------------------------------------------------------------------------------

"""
    for session, stats in statistics.get('session_breakdown', {}).items():
        txt += f"{session:20} | Trades: {stats.get('count', 0):4} | Win Rate: {stats.get('win_rate', 0)*100:5.1f}% | EV: {stats.get('ev', 0):+6.2f}R\n"
    
    txt += """
================================================================================
"""
    return txt
