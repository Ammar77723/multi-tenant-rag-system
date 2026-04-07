import argparse, os, yaml, json, shutil
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from agents.controller import agent
from retrieval.search import mask_pii

def load_cfg(path: str):
    if path and os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    return {}

class Memory:
    def __init__(self, tenant: str, kind: str, base_dir: str):
        self.tenant = tenant
        self.kind = kind
        self.base_dir = base_dir
        self.mem_dir = os.path.join(base_dir, ".state", "memory", tenant)
        self.buffer_path = os.path.join(self.mem_dir, "buffer.jsonl")
        self.summary_path = os.path.join(self.mem_dir, "summary.txt")
        os.makedirs(self.mem_dir, exist_ok=True)
    
    def add_turn(self, user_msg: str, assistant_msg: str):
        """Add a turn to memory (with PII masking)"""
        user_masked = mask_pii(user_msg)
        assistant_masked = mask_pii(assistant_msg)
        
        if self.kind == "buffer":
            with open(self.buffer_path, "a", encoding="utf-8") as f:
                f.write(json.dumps({"user": user_masked, "assistant": assistant_masked}) + "\n")
        elif self.kind == "summary":
            # Update summary using LLM
            self._update_summary(user_masked, assistant_masked)
    
    def _update_summary(self, user_msg: str, assistant_msg: str):
        """Update summary with new turn"""
        from agents.llm import build_messages, call_llm
        
        # Read existing summary
        existing = ""
        if os.path.exists(self.summary_path):
            with open(self.summary_path, "r", encoding="utf-8") as f:
                existing = f.read().strip()
        
        # Create summary prompt
        prompt = f"""Previous summary:
{existing if existing else "None"}

New interaction:
User: {user_msg}
Assistant: {assistant_msg}

Create a concise summary of the conversation so far, focusing on key information and context."""
        
        try:
            messages = build_messages("You are a helpful assistant that summarizes conversations.", prompt)
            summary = call_llm(messages, model="llama-3.1-8b-instant", temperature=0.1, max_tokens=300)
            
            with open(self.summary_path, "w", encoding="utf-8") as f:
                f.write(summary)
        except Exception as e:
            # Fallback: just append to buffer
            with open(self.buffer_path, "a", encoding="utf-8") as f:
                f.write(json.dumps({"user": user_msg, "assistant": assistant_msg}) + "\n")
    
    def get_context(self) -> str:
        """Get memory context for the current query"""
        if self.kind == "buffer":
            if not os.path.exists(self.buffer_path):
                return ""
            turns = []
            with open(self.buffer_path, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        turn = json.loads(line)
                        turns.append(f"User: {turn['user']}\nAssistant: {turn['assistant']}")
            return "\n\n".join(turns[-5:])  # Last 5 turns
        elif self.kind == "summary":
            if not os.path.exists(self.summary_path):
                return ""
            with open(self.summary_path, "r", encoding="utf-8") as f:
                return f.read().strip()
        return ""

def clear_memory(tenant: str, base_dir: str):
    """Clear memory for a tenant"""
    mem_dir = os.path.join(base_dir, ".state", "memory", tenant)
    if os.path.exists(mem_dir):
        shutil.rmtree(mem_dir)

def run_chat_mode(tenant: str, memory_type: str, cfg: dict, base_dir: str):
    """Run interactive chat REPL"""
    print(f"Chat mode for tenant {tenant} (memory: {memory_type})")
    print("Commands: /exit, /clear, /mode buffer, /mode summary")
    print("-" * 50)
    
    memory = Memory(tenant, memory_type, base_dir)
    
    while True:
        try:
            user_input = input("\nYou: ").strip()
            
            if not user_input:
                continue
            
            # Handle commands
            if user_input.startswith("/"):
                if user_input.lower() == "/exit":
                    print("Exiting chat...")
                    break
                elif user_input.lower() == "/clear":
                    clear_memory(tenant, base_dir)
                    memory = Memory(tenant, memory_type, base_dir)
                    print("Memory cleared.")
                    continue
                elif user_input.lower().startswith("/mode "):
                    new_mode = user_input.split()[1].lower()
                    if new_mode in ["buffer", "summary"]:
                        memory_type = new_mode
                        memory = Memory(tenant, memory_type, base_dir)
                        print(f"Memory mode changed to {new_mode}.")
                    else:
                        print("Invalid mode. Use 'buffer' or 'summary'.")
                    continue
                else:
                    print("Unknown command.")
                    continue
            
            # Process query
            result = agent(base_dir, tenant, user_input, cfg, memory=memory)
            print(f"\n{result}")
            
            # Add to memory
            memory.add_turn(user_input, result)
            
        except KeyboardInterrupt:
            print("\nExiting chat...")
            break
        except Exception as e:
            print(f"Error: {e}")
            continue

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--tenant", required=True, help="U1, U2, U3, U4")
    p.add_argument("--query", help="Query string (required for single-turn mode)")
    p.add_argument("--chat", action="store_true", help="Enable chat REPL mode")
    p.add_argument("--config", default="config.yaml")
    p.add_argument("--memory", choices=["buffer","summary","none"], default="none")
    args = p.parse_args()

    cfg = load_cfg(args.config)
    base_dir = os.path.dirname(os.path.dirname(__file__))

    if args.chat:
        # Chat REPL mode
        run_chat_mode(args.tenant, args.memory, cfg, base_dir)
    elif args.query:
        # Single-turn mode
        memory = Memory(args.tenant, args.memory, base_dir) if args.memory != "none" else None
        result = agent(base_dir, args.tenant, args.query, cfg, memory=memory)
        print(result)
    else:
        print("Error: Either --query or --chat must be specified")
        return 1

if __name__ == "__main__":
    main()
