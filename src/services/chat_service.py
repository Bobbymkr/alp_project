import logging
from typing import Dict, Any, Optional

from src.cli import ALPCLI
from src.chat import create_chat_engine


class ChatService:
    """
    Handles interactive chat logic for ALP.
    Extracted from business_logic.py for better modularity.
    """

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        self.config = config
        self.logger = logger
        # Single canonical chat engine (v2.0 composition-based architecture)
        self.engine = create_chat_engine(config, logger)

    def chat_with_knowledge_base(self, cli_interface: ALPCLI) -> bool:
        """
        Interactive chat with the knowledge base using RAG.

        Args:
            cli_interface: CLI interface for user interaction

        Returns:
            True if chat was successful, False otherwise
        """
        cli_interface.show_header("💬 Knowledge Base Chat")
        cli_interface.show_info(
            "Type your questions below. Type 'exit' or 'quit' to return to the main menu."
        )

        try:
            # Main chat loop
            while True:
                # Get user question
                question = cli_interface.input_prompt(
                    "\n[bold green]What would you like to know?[/bold green] "
                )

                # Check for exit commands
                if question.lower() in ["exit", "quit"]:
                    cli_interface.show_info("\nExiting chat mode. Goodbye!")
                    break

                # Skip empty questions
                if not question.strip():
                    continue

                # Process question
                try:
                    with cli_interface.console.status(
                        "[bold cyan]Thinking and searching knowledge base..."
                    ):
                        self.logger.info(f"Processing question: {question}")

                        # Use the new v2.0 ChatEngine API
                        response = self.engine.ask_question(question)

                        # The new engine returns a dict with 'answer', 'sources', 'metadata'
                        answer = response.get("answer", "No answer generated.")
                        sources = response.get("sources", [])

                    # Display answer
                    cli_interface.console.print("\n[bold blue]ALP:[/bold blue]")
                    cli_interface.show_markdown(answer)

                    # Display sources if available
                    if sources:
                        cli_interface.console.print(
                            "\n[bold yellow]Sources:[/bold yellow]"
                        )
                        for idx, source in enumerate(sources, 1):
                            # The v2.0 engine returns SourceDocument objects
                            doc_id = getattr(source, "id", "Unknown")
                            metadata = getattr(source, "metadata", {})
                            source_file = metadata.get("source_file", "Unknown Source")
                            page = metadata.get("page_number", "N/A")
                            score = getattr(source, "score", 0.0)

                            cli_interface.console.print(
                                f"  [dim]{idx}. {source_file} (Page {page}) - Match: {score:.2f}[/dim]"
                            )

                    self.logger.info(
                        f"Answer provided successfully with {len(sources)} sources"
                    )

                except Exception as e:
                    self.logger.error(f"Error processing question: {e}")
                    cli_interface.show_error(
                        f"I'm sorry, I encountered an error while processing your question: {e}"
                    )

            return True

        except KeyboardInterrupt:
            # Handle Ctrl+C gracefully
            cli_interface.show_info(
                "\nChat interrupted by user. Returning to main menu."
            )
            return True
        except Exception as e:
            self.logger.error(f"Chat session failed: {e}")
            cli_interface.show_error(f"Chat session failed: {e}")
            return False
