import os
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()

supabase_url = os.environ.get("SUPABASE_URL")
supabase_key = os.environ.get("SUPABASE_KEY")

supabase_client: Client = create_client(supabase_url, supabase_key)

def get_supabase_client() -> Client:
    """Returns the Supabase client."""
    return supabase_client
