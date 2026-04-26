import argparse
import sys
from .factory import create_protein_agent

def main():
    parser = argparse.ArgumentParser(description="Protein Design Agent CLI")
    parser.add_argument("--query", required=True, help="Natural language query for the agent")
    parser.add_argument("--tool", choices=["bindcraft", "boltzgen", "rfdiffusion", "pxdesign"], 
                        help="Pre-select a tool to restrict the agent (optional)")
    parser.add_argument("--target", help="Specify a target to load specific system prompts (optional)")
    parser.add_argument("--dry-run", action="store_true", help="Run in dry-run mode (no command execution)")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose output from the agent")
    
    args = parser.parse_args()

    try:
        agent = create_protein_agent(dry_run=args.dry_run, verbose=args.verbose, target=args.target)
        
        # If a tool is pre-selected, we tell the agent to use it.
        if args.tool:
            query = f"Using the {args.tool} tool, {args.query}"
        else:
            query = args.query
            
        print(f"Agent is processing query: {query}")
        response = agent.invoke({"input": query})
        
        print("\n--- Agent Response ---")
        print(response.get("output", "No response from agent"))
        
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
