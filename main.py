"""F1 Race Analyst - CLI Entry Point."""

import argparse
import os
from dotenv import load_dotenv

from graph import run_analysis


def main():
    """Main CLI entry point."""
    load_dotenv()
    
    # Check for API key
    if not os.getenv("OPENAI_API_KEY"):
        print("Error: OPENAI_API_KEY environment variable not set.")
        print("Create a .env file with: OPENAI_API_KEY=your-key-here")
        return
    
    parser = argparse.ArgumentParser(
        description="F1 Race Analyst - Multi-Agent Race Analysis System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --year 2023 --gp "Italy"
  python main.py --year 2023 --gp "Netherlands" --driver 1
  python main.py --query "Analyze Verstappen's strategy at Monza 2023"
        """,
    )
    
    parser.add_argument(
        "--year",
        type=int,
        help="Year of the Grand Prix (e.g., 2023)",
    )
    parser.add_argument(
        "--gp",
        type=str,
        help="Grand Prix location (e.g., 'Italy', 'Netherlands', 'Monaco')",
    )
    parser.add_argument(
        "--driver",
        type=int,
        help="Optional driver number to focus on (e.g., 1 for Verstappen)",
    )
    parser.add_argument(
        "--query",
        type=str,
        help="Free-form query (overrides --year/--gp)",
    )
    parser.add_argument(
        "--model",
        type=str,
        default="gpt-4o-mini",
        help="OpenAI model to use (default: gpt-4o-mini)",
    )
    
    args = parser.parse_args()
    
    # Build query
    if args.query:
        query = args.query
    elif args.year and args.gp:
        query = f"Analyze the {args.year} {args.gp} Grand Prix race strategy"
        if args.driver:
            query += f", focusing on driver #{args.driver}"
    else:
        parser.print_help()
        print("\nError: Provide either --query OR both --year and --gp")
        return
    
    print(f"🏎️  F1 Race Analyst")
    print(f"📊 Query: {query}")
    print(f"🤖 Model: {args.model}")
    print("-" * 50)
    print("Analyzing... (this may take a minute)\n")
    
    try:
        report = run_analysis(query, model_name=args.model)
        print(report)
    except Exception as e:
        print(f"Error: {e}")
        raise


if __name__ == "__main__":
    main()
