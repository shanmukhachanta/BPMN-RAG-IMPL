"""
Main Application - Generate Camunda Workflows from Natural Language
"""

from workflow_generator import CamundaWorkflowGenerator
import sys
import os
from datetime import datetime


def save_workflow(xml_content: str, output_dir: str = "generated_workflows") -> str:
    """
    Save generated workflow to file
    
    Args:
        xml_content: BPMN XML content
        output_dir: Directory to save workflows
        
    Returns:
        Path to saved file
    """
    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)
    
    # Generate filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"workflow_{timestamp}.bpmn"
    filepath = os.path.join(output_dir, filename)
    
    # Save XML
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(xml_content)
    
    return filepath


def interactive_mode(generator: CamundaWorkflowGenerator):
    """
    Interactive mode for workflow generation
    
    Args:
        generator: CamundaWorkflowGenerator instance
    """
    print("\n" + "=" * 60)
    print("Camunda Workflow Generator - Interactive Mode")
    print("=" * 60)
    print("\nDescribe the workflow you want to create.")
    print("Type 'quit' or 'exit' to stop.\n")
    
    while True:
        try:
            # Get user input
            print("-" * 60)
            user_request = input("\nYour workflow request: ").strip()
            
            if user_request.lower() in ['quit', 'exit', 'q']:
                print("\nGoodbye!")
                break
            
            if not user_request:
                print("Please enter a workflow description.")
                continue
            
            # Generate workflow
            result = generator.generate_workflow(
                user_request=user_request,
                verbose=True
            )
            
            # Validate
            validation = generator.validate_workflow(result['xml'])
            
            print("\n" + "=" * 60)
            print("Validation Results")
            print("=" * 60)
            print(f"Valid: {validation['valid']}")
            
            if validation['issues']:
                print("\nIssues found:")
                for issue in validation['issues']:
                    print(f"  ⚠️  {issue}")
            else:
                print("✓ No issues found")
            
            # Show XML preview
            print("\n" + "=" * 60)
            print("Generated BPMN XML (Preview)")
            print("=" * 60)
            
            # Show first 500 characters
            preview = result['xml'][:500]
            print(preview)
            if len(result['xml']) > 500:
                print(f"\n... ({len(result['xml']) - 500} more characters)")
            
            # Ask to save
            save_choice = input("\nSave this workflow? (yes/no): ").strip().lower()
            
            if save_choice in ['yes', 'y']:
                filepath = save_workflow(result['xml'])
                print(f"\n✓ Workflow saved to: {filepath}")
                print("\nYou can import this file into Camunda Modeler!")
            
            # Ask to see full XML
            show_full = input("\nShow full XML? (yes/no): ").strip().lower()
            if show_full in ['yes', 'y']:
                print("\n" + "=" * 60)
                print("Full BPMN XML")
                print("=" * 60)
                print(result['xml'])
            
        except KeyboardInterrupt:
            print("\n\nInterrupted. Goodbye!")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}")
            print("Please try again with a different request.")


def single_generation(user_request: str, generator: CamundaWorkflowGenerator, save: bool = True):
    """
    Generate a single workflow from command line argument
    
    Args:
        user_request: Workflow description
        generator: CamundaWorkflowGenerator instance
        save: Whether to save the workflow
    """
    print("\n" + "=" * 60)
    print("Generating Workflow")
    print("=" * 60)
    print(f"\nRequest: {user_request}\n")
    
    # Generate
    result = generator.generate_workflow(
        user_request=user_request,
        verbose=True
    )
    
    # Validate
    validation = generator.validate_workflow(result['xml'])
    
    print("\n" + "=" * 60)
    print("Validation Results")
    print("=" * 60)
    print(f"Valid: {validation['valid']}")
    
    if validation['issues']:
        print("\nIssues:")
        for issue in validation['issues']:
            print(f"  ⚠️  {issue}")
    
    # Show XML
    print("\n" + "=" * 60)
    print("Generated BPMN XML")
    print("=" * 60)
    print(result['xml'])
    
    # Save
    if save:
        filepath = save_workflow(result['xml'])
        print("\n" + "=" * 60)
        print(f"✓ Workflow saved to: {filepath}")
        print("=" * 60)


def main():
    """Main entry point"""
    
    # Configuration
    LLM_MODEL = "llama3.1"  # Changed from qwen2.5-coder to available model
    EMBEDDING_MODEL = "nomic-embed-text"
    
    print("\n" + "=" * 60)
    print("Camunda 8.5 Workflow Generator")
    print("Powered by RAG + Ollama")
    print("=" * 60)
    print(f"\nLLM Model: {LLM_MODEL}")
    print(f"Embedding Model: {EMBEDDING_MODEL}")
    
    # Check if database exists
    if not os.path.exists("./chroma_db"):
        print("\n❌ Error: Database not found!")
        print("\nPlease run setup first:")
        print("  python3 setup_database.py")
        sys.exit(1)
    
    # Initialize generator
    print("\nInitializing workflow generator...")
    try:
        generator = CamundaWorkflowGenerator(
            llm_model=LLM_MODEL,
            embedding_model=EMBEDDING_MODEL
        )
    except Exception as e:
        print(f"\n❌ Error initializing generator: {e}")
        print("\nTroubleshooting:")
        print("1. Ensure Ollama is running: ollama serve")
        print(f"2. Ensure models are available:")
        print(f"   ollama pull {LLM_MODEL}")
        print(f"   ollama pull {EMBEDDING_MODEL}")
        sys.exit(1)
    
    # Check command line arguments
    if len(sys.argv) > 1:
        # Single generation mode
        user_request = " ".join(sys.argv[1:])
        single_generation(user_request, generator)
    else:
        # Interactive mode
        interactive_mode(generator)


if __name__ == "__main__":
    main()
