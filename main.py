"""
ALP Main Entry Point
Version: 1.0.1 - Fixed first-run authentication flow
Description: Entry point with security check and interactive menu
Follows PROJECT RULES: Security First, User Authentication
"""

import sys
import os
import logging
from getpass import getpass
from typing import Optional

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.utils import (
    load_config, 
    setup_logging_advanced, 
    ensure_directories_exist,
    display_banner
)
from src.security import SecurityManager


class ALPApplication:
    """
    Main application class for the Autonomous Learning Partner.
    """
    
    def __init__(self):
        """Initialize the ALP application."""
        self.config = None
        self.logger = None
        self.security_manager = None
        self.authenticated = False
    
    def initialize(self) -> bool:
        """
        Initialize the application.
        
        Returns:
            True if initialization successful, False otherwise
        """
        try:
            # Load configuration
            self.config = load_config()
            
            # Setup logging
            self.logger = setup_logging_advanced(self.config)
            self.logger.info("=" * 60)
            self.logger.info("ALP Application Starting...")
            self.logger.info("=" * 60)
            
            # Ensure all directories exist
            ensure_directories_exist(self.config)
            self.logger.info("Directory structure verified")
            
            # Initialize security manager
            self.security_manager = SecurityManager(self.config)
            self.logger.info("Security manager initialized")
            
            return True
            
        except Exception as e:
            print(f"Error during initialization: {e}")
            if self.logger:
                self.logger.error(f"Initialization failed: {e}")
            return False
    
    def handle_first_run(self) -> bool:
        """
        Handle first-time setup (password creation).
        
        Returns:
            True if setup successful, False otherwise
        """
        print("\n" + "=" * 60)
        print("FIRST TIME SETUP")
        print("=" * 60)
        print("\nWelcome to the Autonomous Learning Partner!")
        print("Before we begin, you need to set a master password.")
        print("\nPassword Requirements:")
        print("  - Minimum 8 characters")
        print("  - This password will protect your system")
        print("  - Keep it safe - it cannot be recovered if lost")
        print()
        
        max_attempts = 3
        for attempt in range(max_attempts):
            password = getpass("Enter master password: ")
            
            if len(password) < 8:
                print("✗ Password must be at least 8 characters")
                continue
            
            password_confirm = getpass("Confirm master password: ")
            
            if password != password_confirm:
                print("✗ Passwords do not match")
                continue
            
            # Set the password
            if self.security_manager.set_master_password(password):
                print("\n✓ Master password set successfully!")
                self.logger.info("Master password configured")
                return True
            else:
                print("✗ Error setting password")
                return False
        
        print("\n✗ Too many failed attempts")
        return False
    
    def authenticate_user(self) -> bool:
        """
        Authenticate the user with master password.
        
        Returns:
            True if authentication successful, False otherwise
        """
        print("\n" + "=" * 60)
        print("AUTHENTICATION REQUIRED")
        print("=" * 60)
        
        max_attempts = 3
        for attempt in range(1, max_attempts + 1):
            password = getpass(f"\nEnter master password (Attempt {attempt}/{max_attempts}): ")
            
            if self.security_manager.authenticate(password):
                print("✓ Authentication successful!")
                self.logger.info("User authenticated successfully")
                self.authenticated = True
                return True
            else:
                print("✗ Authentication failed - incorrect password")
                self.logger.warning(f"Failed authentication attempt {attempt}")
        
        print("\n✗ Maximum authentication attempts exceeded")
        self.logger.error("Authentication failed - max attempts exceeded")
        return False
    
    def display_main_menu(self) -> None:
        """Display the main menu."""
        print("\n" + "=" * 60)
        print("MAIN MENU")
        print("=" * 60)
        print("\n1. Ingest New Books (Process PDFs)")
        print("2. Chat with Knowledge Base")
        print("3. Run Consistency Check")
        print("4. Create Backup")
        print("5. View Statistics")
        print("6. Settings")
        print("0. Exit")
        print()
    
    def handle_menu_choice(self, choice: str) -> bool:
        """
        Handle user's menu choice.
        
        Args:
            choice: User's menu selection
            
        Returns:
            True to continue, False to exit
        """
        if choice == "0":
            return False
        elif choice == "1":
            self.ingest_books()
        elif choice == "2":
            self.chat_with_knowledge_base()
        elif choice == "3":
            print("\n[Feature: Consistency Check]")
            print("This feature will be implemented in Week 7-8")
            print("Status: Coming Soon")
        elif choice == "4":
            self.create_backup()
        elif choice == "5":
            self.display_statistics()
        elif choice == "6":
            self.display_settings()
        else:
            print("\n✗ Invalid choice. Please try again.")
        
        return True
    
    def ingest_books(self) -> None:
        """Process PDFs from data/new_books directory."""
        print("\n" + "=" * 60)
        print("INGEST NEW BOOKS")
        print("=" * 60)
        
        from src.utils import count_files_in_directory, calculate_file_hash
        from src.ingest import IngestionOrchestrator
        from src.audit import verify_document
        
        new_books_dir = self.config.get('paths', {}).get('new_books_dir', 'data/new_books')
        
        # Check for PDFs
        pdf_count = count_files_in_directory(new_books_dir)
        
        if pdf_count == 0:
            print(f"\n✗ No PDF files found in {new_books_dir}")
            print("Please add PDF files to the directory and try again.")
            return
        
        print(f"\nFound {pdf_count} PDF file(s) to process")
        print("\nStarting ingestion pipeline...")
        print("=" * 60)
        
        # Initialize orchestrator
        orchestrator = IngestionOrchestrator(self.config, self.logger)
        
        # Get list of PDFs
        pdf_files = []
        for filename in os.listdir(new_books_dir):
            if filename.lower().endswith('.pdf'):
                pdf_files.append(os.path.join(new_books_dir, filename))
        
        # Process each PDF
        success_count = 0
        failure_count = 0
        success_hashes = []
        
        for pdf_path in pdf_files:
            print(f"\n📄 Processing: {os.path.basename(pdf_path)}")
            print("-" * 60)
            
            try:
                result = orchestrator.process_single_file(pdf_path)
                
                if result.success:
                    print(f"✓ Success!")
                    print(f"  - Chunks created: {result.chunks_created}")
                    print(f"  - Processing time: {result.processing_time:.2f}s")
                    success_count += 1
                    
                    # Store hash for audit
                    try:
                        file_hash = calculate_file_hash(pdf_path)
                        success_hashes.append((file_hash, os.path.basename(pdf_path)))
                    except Exception as e:
                        self.logger.warning(f"Could not calculate hash for {pdf_path}: {e}")
                else:
                    print(f"✗ Failed: {result.error_message}")
                    failure_count += 1
                    
            except Exception as e:
                print(f"✗ Unexpected error: {e}")
                self.logger.error(f"Unexpected error processing {pdf_path}: {e}")
                failure_count += 1
        
        # Summary
        print("\n" + "=" * 60)
        print("INGESTION SUMMARY")
        print("=" * 60)
        print(f"Total files: {pdf_count}")
        print(f"✓ Successful: {success_count}")
        print(f"✗ Failed: {failure_count}")
        print("=" * 60)
        
        # Show audit results if any files were processed successfully
        if success_hashes:
            print("\n📊 Audit scores are displayed above for each document")
            print("   Check logs/audit_report.txt for detailed results")
        
        print("\n✓ Ingestion complete!")
        input("\nPress Enter to continue...")
    
    def create_backup(self) -> None:
        """Create a backup of the database."""
        print("\n[Creating Backup...]")
        
        chroma_db_dir = self.config.get('paths', {}).get('chroma_db_dir', 
                                                          'data/chroma_db')
        
        if not os.path.exists(chroma_db_dir):
            print("✗ No database found to backup")
            return
        
        backup_path = self.security_manager.create_backup(chroma_db_dir, 
                                                           "chroma_db_backup")
        
        if backup_path:
            print(f"✓ Backup created successfully: {backup_path}")
            
            # Cleanup old backups
            max_backups = self.config.get('backup', {}).get('max_backup_count', 5)
            self.security_manager.cleanup_old_backups(max_backups)
        else:
            print("✗ Backup failed")
    
    def display_statistics(self) -> None:
        """Display system statistics."""
        print("\n" + "=" * 60)
        print("SYSTEM STATISTICS")
        print("=" * 60)
        
        from src.utils import count_files_in_directory
        
        new_books_dir = self.config.get('paths', {}).get('new_books_dir', 
                                                          'data/new_books')
        chroma_db_dir = self.config.get('paths', {}).get('chroma_db_dir', 
                                                          'data/chroma_db')
        backups_dir = self.config.get('paths', {}).get('backups_dir', 
                                                        'data/backups')
        
        print(f"\nPending Books: {count_files_in_directory(new_books_dir)}")
        print(f"Database Status: {'Initialized' if os.path.exists(chroma_db_dir) else 'Not Created'}")
        print(f"Backups Available: {count_files_in_directory(backups_dir, '.enc')}")
        print(f"\nVersion: {self.config.get('system', {}).get('version', '1.0.0')}")
        print(f"Environment: {self.config.get('system', {}).get('environment', 'development')}")
    
    def chat_with_knowledge_base(self) -> None:
        """Interactive chat with the knowledge base using RAG."""
        print("\n" + "=" * 60)
        print("CHAT WITH KNOWLEDGE BASE")
        print("=" * 60)
        
        from src.chat import create_chat_engine
        
        # Check if database exists
        chroma_db_dir = self.config.get('paths', {}).get('chroma_db_dir', 'data/chroma_db')
        
        if not os.path.exists(chroma_db_dir):
            print("\n✗ No knowledge base found!")
            print("Please ingest documents first (Option 1: Ingest New Books)")
            input("\nPress Enter to continue...")
            return
        
        print("\n⏳ Initializing chat engine...")
        print("This may take a few minutes on first run (downloading model)...")
        print()
        
        # Create chat engine
        chat_engine = create_chat_engine(self.config, self.logger)
        
        if not chat_engine:
            print("\n✗ Failed to initialize chat engine")
            print("Check logs for details")
            input("\nPress Enter to continue...")
            return
        
        # Interactive chat loop
        print("\n" + "=" * 60)
        print("Chat is ready! Ask questions about your documents.")
        print("Commands:")
        print("  - Type your question and press Enter")
        print("  - Type 'exit' or 'quit' to return to main menu")
        print("  - Type 'help' for tips")
        print("=" * 60)
        
        while True:
            try:
                # Get user question
                print()
                question = input("You: ").strip()
                
                # Handle commands
                if not question:
                    continue
                
                if question.lower() in ['exit', 'quit', 'q']:
                    print("\n✓ Returning to main menu...")
                    break
                
                if question.lower() == 'help':
                    print("\nTIPS FOR BETTER ANSWERS:")
                    print("  - Ask specific questions about your documents")
                    print("  - Be clear and concise")
                    print("  - The system only answers from ingested documents")
                    print("  - If answer not found, try rephrasing your question")
                    continue
                
                # Ask question
                print("\nALP: ", end="", flush=True)
                result = chat_engine.ask_question(question)
                
                # Display formatted response
                if result['success']:
                    print()
                    print(chat_engine.format_response(result))
                else:
                    print(f"\n✗ Error: {result['answer']}")
                
            except KeyboardInterrupt:
                print("\n\n✓ Chat interrupted. Returning to main menu...")
                break
            except Exception as e:
                print(f"\n✗ Error: {e}")
                self.logger.error(f"Error in chat loop: {e}")
        
        print()
        input("Press Enter to continue...")
    
    def display_settings(self) -> None:
        """Display current settings."""
        print("\n" + "=" * 60)
        print("CURRENT SETTINGS")
        print("=" * 60)
        
        model_config = self.config.get('model', {})
        rag_config = self.config.get('rag', {})
        
        print(f"\nLLM Model: {model_config.get('llm_model_name', 'Not Set')}")
        print(f"Embedding Model: {model_config.get('embedding_model_name', 'Not Set')}")
        print(f"Device: {model_config.get('embedding_device', 'Not Set')}")
        print(f"\nRAG Settings:")
        print(f"  - Retrieval Top K: {rag_config.get('retrieval_top_k', 5)}")
        print(f"  - Strict Mode: {rag_config.get('strict_mode', True)}")
        print(f"  - Citations: {rag_config.get('include_citations', True)}")
    
    def run(self) -> int:
        """
        Run the main application loop.
        
        Returns:
            Exit code (0 for success, 1 for error)
        """
        # Display banner
        display_banner()
        
        # Initialize application
        if not self.initialize():
            print("\n✗ Application initialization failed")
            return 1
        
        # Check if authentication is required
        if not self.config.get('security', {}).get('require_authentication', True):
            self.authenticated = True
            self.logger.info("Authentication disabled in config")
        else:
            # Handle first run or authentication
            if self.security_manager.is_first_run():
                if not self.handle_first_run():
                    return 1
                # After first-run setup, user is already authenticated
                self.authenticated = True
                self.logger.info("User authenticated via first-run setup")
            else:
                # Authenticate existing user
                if not self.authenticate_user():
                    return 1
        
        # Main application loop
        print("\n✓ Welcome to ALP!")
        self.logger.info("User session started")
        
        try:
            while True:
                self.display_main_menu()
                choice = input("Enter your choice: ").strip()
                
                if not self.handle_menu_choice(choice):
                    break
            
            print("\n" + "=" * 60)
            print("Thank you for using ALP!")
            print("=" * 60)
            self.logger.info("User session ended normally")
            return 0
            
        except KeyboardInterrupt:
            print("\n\nSession interrupted by user")
            self.logger.info("User session interrupted (Ctrl+C)")
            return 0
        except Exception as e:
            print(f"\n✗ Unexpected error: {e}")
            self.logger.error(f"Unexpected error in main loop: {e}", exc_info=True)
            return 1


def main():
    """Main entry point."""
    app = ALPApplication()
    exit_code = app.run()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()

