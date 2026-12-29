import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
import random
import time
from tavily import TavilyClient
from pydantic import BaseModel,Field
from typing import List,Union,Literal
import sys
from pathlib import Path

from configration import (MODEL_TO_CATEOGRY,NUMBER_TO_CATEGORY,FREE_MODELS_GROQ,PROVIDER_CONFIG)

class SearchRequest(BaseModel):
    action:Literal["search"]="search"
    query_to_tavily:str=Field(description="The search query.")

class DirectAnswer(BaseModel):
    action:Literal["answer"]="answer"
    final_answer:str=Field(description="The final answer to the user.")
    question_asked:str=Field(description="The question asked to the user to keep the conversation going.")

class FinalLlmAnswer(BaseModel):
    decision: Union[SearchRequest,DirectAnswer]=Field(discriminator="action")

def verify_environment():
    if not Path(".env").is_file():
        print("ENV FILE IS NOT FOUND.\nPLEASE CREATE ONE BASED ON INSTRUCTIONS GIVEN IN READ ME.\nEXITING THIS FILE--")
        sys.exit(1)
    load_dotenv()

def get_api_provider():
    while True:
        provider=input("""CHOOSE YOUR AI MODEL-
            1. Openrouter (Recommended)
            2. Nvidia       
            """).strip()
        provider=MODEL_TO_CATEOGRY.get(provider,provider.capitalize())
        if provider in PROVIDER_CONFIG:
            break
        print("Not a valid option, try again")

    while True:
        chosen_base_url,env_key,cateogry,improver,global_fallback,alt_name=PROVIDER_CONFIG[provider]
        chosen_api_key=os.getenv(env_key)
        if chosen_api_key:
            return provider,chosen_base_url,chosen_api_key,improver,cateogry,global_fallback

        print(f"\nNO {env_key.replace('_',' ')} FOUND. MODEL WILL BE UNABLE TO ANSWER.\n")
        print("NOTE THAT WITHOUT NVIDIA API KEY OR OPENROUTER API KEY THE SCRIPT WILL NOT WORK\n")
        while True:
            fallback_q=input(f"DO YOU WANT TO FALLBACK TO {alt_name} FOR ANSWERING? (Y/N)").lower().strip()
            if fallback_q in ("y","yes"):
                provider="Nvidia" if provider=="Openrouter" else "Openrouter"
                break
            elif fallback_q in ("n","no"):
                print("EXITING THE FILE--")
                sys.exit(1 if provider=="Openrouter" else None)
            print("Invalid input.Please enter 'y' or 'n'\n")

def get_user_priority(cateogry):
    while True:
        priority=input("""What is your priority?    
        1. Speed
        2. Research
        3. Coding
        4. Business
        """).strip()
        priority=NUMBER_TO_CATEGORY.get(priority,priority.capitalize())
        if priority in cateogry:
            return cateogry[priority]
        print("Not a valid option,try again")

def improve_user_prompt(user_input,previous_question,improver_list,base_url,api_key):
    sys_prompt=f"""You are a prompt improver.ONLY print the single best improved prompt nothing else.
                    To help you understand context, the last question which the AI asked the user is:
                    {previous_question}

                    Rewrite the user's message into a clearer, more concise prompt.
                    Do not answer the request output ONLY the single best improved prompt and nothing else.

                Example:
                Input: "Explain Elon Musk and Jeff Bezos connection to daily trade actually leave out Jeff Bezos and include finance too"
                Output: "Establish Elon Musks connection with daily trade and finance"
                """

    available_improvers=list(improver_list)
    while available_improvers:
        chosen_model2=random.choice(available_improvers)
        try:
            llm=ChatOpenAI(model=chosen_model2,base_url=base_url,api_key=api_key)
            for inner_attempts in range(3):
                improved_prompt=llm.invoke([("system",sys_prompt),("user",user_input)]).content
                if "<|" not in improved_prompt:
                    print("\nImproved Prompt:\n"+improved_prompt)
                    return improved_prompt
                print("THE MODEL THREW AN ERROR RETRYING.")
            available_improvers.remove(chosen_model2)
        except Exception as e:
            print(f"Model {chosen_model2} failed at the task({e}).\nRetrying with another model ")
            available_improvers.remove(chosen_model2)

    print("ALL PRIMARY IMPROVER MODELS FAILED. SWITCHING TO GROQ.")
    if os.getenv("GROQ_API_KEY"):
        groq_improvers=list(FREE_MODELS_GROQ)
        while groq_improvers:
            chosen_model3=random.choice(groq_improvers)
            try:
                
                GROQ_URL="https://"+"api."+"groq.com"+"/openai/v1"
                groq_llm=ChatOpenAI(model=chosen_model3,base_url=GROQ_URL,api_key=os.getenv("GROQ_API_KEY"))

                improved_prompt=groq_llm.invoke([("system",sys_prompt),("user",user_input)]).content
                print(f"\nImproved Prompt:\n{improved_prompt}")
                return improved_prompt
            except Exception as e:
                print(f"Groq model {chosen_model3} failed at the task ({e}). Retrying with another Groq model.")
                groq_improvers.remove(chosen_model3)
    else:
        input("\nNO GROQ API KEY FOUND. MODEL WILL BE UNABLE TO FALLBACK THROUGH GROQ.\nPRESS ENTER TO CONTINUE--\n")

    print("ALL IMPROVERS INCLUDING GROQ FAILED. USING ORIGNAL RAW OUTPUT.")
    return user_input

def summarise_history(conversation_history:List[tuple],previous_question:str,fallback_pool:List[str],base_url:str,api_key:str):
    print("PLZ WAIT..\nSUMMARISING THE CONVERSATION SO FAR--\n")
    summary_fallback=list(fallback_pool)
    while summary_fallback:
        chosen_summary_model=random.choice(summary_fallback)
        try:
            summary_llm=ChatOpenAI(model=chosen_summary_model,base_url=base_url,api_key=api_key,timeout=200,max_retries=1)
            summary_data=summary_llm.invoke(
                [("system","Summarize the conversation so far. Split the summary into two clear sections: user questions and AI responses.")]+conversation_history
            ).content
            return [("assistant",f"Summary of previous context: {summary_data}"),("assistant",previous_question)],summary_data
        except:
            summary_fallback.remove(chosen_summary_model)

    print("WARNING: All fallback models failed to summarize. Continuing with full context.")
    return conversation_history,None

def execute_tavily_search(query:str,timeout:int=None):
    kwargs={"api_key":os.getenv("TAVILY_API_KEY")}
    if timeout is not None:
        kwargs["timeout"]=timeout
    query_results=TavilyClient(**kwargs).search(query)["results"]
    search_results=[("user",f"SEARCH RESULTS {r['title']} {r['content']}") for r in query_results]
    return search_results,len(query_results)

def try_model_pool(model_pool:List[str],base_url:str,api_key:str,conversation_history:List[tuple],full_history:List[tuple],conversation_questions:List[str],previous_question:str,token_used:int,history_points:int,start:float,is_fallback:bool=False):
    available_models=list(model_pool)
    has_tavily_file=bool(os.getenv("TAVILY_API_KEY"))

    while available_models:
        chosen_model=random.choice(available_models)
        if not is_fallback:
            print(f"Selected {chosen_model} for answering the user")

        try:
            answer_llm=ChatOpenAI(model=chosen_model,base_url=base_url,api_key=api_key,timeout=60,max_retries=1)

            if has_tavily_file:
                response=answer_llm.with_structured_output(FinalLlmAnswer,include_raw=True).invoke(
                    [("system","""You are an AI assistant.
                    Decide whether u need to run a live web search for answering the user accurately or if you can provide a direct answer.
                    End your response with one relevant question if you decide not to search and want to continue the conversation naturally.
                    Here is the history of the conversation helping you to understand context.""")]+conversation_history
                )
                decision_object=response["parsed"].decision if response["parsed"] is not None else None
            else:
                input("\nNO TAVILY API KEY FOUND. MODEL WILL BE UNABLE TO PULL LIVE SEARCHES THROUGH TAVILY.\nPRESS ENTER TO CONTINUE--\n")
                response=answer_llm.with_structured_output(DirectAnswer,include_raw=True).invoke(
                    [("system","""You are an AI assistant.
                    Provide a direct answer to the user.
                    End your response with one relevant question if you decide not to search and want to continue the conversation naturally.
                    Here is the history of the conversation helping you to understand context.""")]+conversation_history
                )
                decision_object=response["parsed"]

            if response["parsed"] is None:
                print(f"Model {chosen_model} threw an error. Retrying with another model.")
                available_models.remove(chosen_model)
                continue

            tokens_from_router=response["raw"].usage_metadata["total_tokens"]

            if isinstance(decision_object,SearchRequest):
                query=decision_object.query_to_tavily
                search_results,num_results=execute_tavily_search(query,timeout=30 if is_fallback else None)
                web_results_analyzed=answer_llm.invoke(
                    [("system","""Answer the user's question clearly and helpfully.
                End your response with one relevant follow-up question to continue the conversation naturally.
                Here is the history of the conversation aiding you in understanding the context.""")]+search_results+conversation_history
                )
                output_text=web_results_analyzed.content
                history_entry=f"[System Note: A web search was performed for the query--{query}. Summary of findings provided to user: {output_text}]"
                token_used+=tokens_from_router+web_results_analyzed.usage_metadata["total_tokens"]
                history_points+=(num_results+1) if is_fallback else 1

            elif isinstance(decision_object,DirectAnswer):
                output_text=decision_object.final_answer
                history_entry=output_text
                token_used+=tokens_from_router
                history_points+=1

            conversation_history.append(("assistant",history_entry))
            full_history.append(("assistant",history_entry))
            print(f"\nFINAL ANSWER\n{output_text}")

            if isinstance(decision_object,DirectAnswer):
                previous_question=decision_object.question_asked
                conversation_questions.append(previous_question)
                conversation_history.append(("assistant",previous_question))

            print(f"Response took {time.time()-start:.2f} seconds")
            print(f"Total tokens used are {token_used}.")
            return True,chosen_model,previous_question,token_used,history_points

        except Exception as e:
            print(f"Model {chosen_model} failed at the task ({e}).Retrying with another model." if is_fallback else f"Model {chosen_model} failed at the task({e}).Retrying with another model ")
            available_models.remove(chosen_model)

    return False,None,previous_question,token_used,history_points

def generate_assistant_response(chosen_category:List[str],global_fallback:List[str],base_url:str,api_key:str,conversation_history:List[tuple],full_history:List[tuple],conversation_questions:List[str],previous_question:str,token_used:int,history_points:int,start:float):
    res=try_model_pool(chosen_category,base_url,api_key,conversation_history,full_history,conversation_questions,previous_question,token_used,history_points,start,is_fallback=False)
    if not res[0]:
        print("ALL MODELS FROM THE DESIGNATED CATEOGRY FAILED. SWITCHING TO GLOBAL FALLBACK POOL OF MODELS.")
        res=try_model_pool(global_fallback,base_url,api_key,conversation_history,full_history,conversation_questions,previous_question,token_used,history_points,start,is_fallback=True)
    return res


def main():
    verify_environment()
    print("\nPROMPT RELAY ORCHESTRATOR\n")

    provider,chosen_base_url,chosen_api_key,improver_list,category,global_fallback=get_api_provider()
    chosen_category=get_user_priority(category)

    summarised_data,full_history,conversation_history,conversation_questions=[],[],[],[]
    previous_question="This is the very first message."
    token_used,history_points=0,0

    print("Hello! How can I help you today? ")

    while True:
        user_input=input("You: ")
        print("\nDEBUGGING-",user_input)
        start=time.time()

        cleaned_prompt=improve_user_prompt(user_input,previous_question,improver_list,chosen_base_url,chosen_api_key)
        conversation_history.append(("user",cleaned_prompt))
        full_history.append(("user",cleaned_prompt))

        answer_success,active_model,previous_question,token_used,history_points=generate_assistant_response(
            chosen_category,global_fallback,chosen_base_url,chosen_api_key,conversation_history,full_history,conversation_questions,previous_question,token_used,history_points,start
        )

        if not answer_success:
            print("""ALL MODELS FAILED. 
            PLEASE CHECK YOUR API KEYS AND ENSURE THAT YOU HAVE NOT EXHAUSTED YOUR LIMITS.
            TRY USING ANOTHER PROVIDER.""")
            break

        if history_points>=6:
            conversation_history,summary_text=summarise_history(conversation_history,previous_question,global_fallback,chosen_base_url,chosen_api_key)
            if summary_text:
                summarised_data.append(summary_text)
                full_history.append(("system",f"Context summary generated---{summary_text}"))
            history_points=1


if __name__=="__main__":
    main()
