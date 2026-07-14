# Video Script — AI-First CRM HCP Module Demo (Live Groq Mode)

Read this line by line while recording. Total time: about 12-14 minutes.
Speak slowly and clearly. Simple English is used on purpose.

---

## Before You Start (Checklist)

- [ ] Backend is running (`uvicorn` terminal window open, no errors)
- [ ] Frontend is running (`npm run dev`, browser open at `http://localhost:5173`)
- [ ] `GROQ_API_KEY` is set in `backend/.env` (real Groq responses, not mock mode)
- [ ] Screen recording software is ready (Win + G, or OBS)
- [ ] Microphone is working

---

## Part 1: Introduction (30 seconds)

> "Hi, my name is Shashwat. In this video, I will show my submission for the
> AI-First CRM HCP Module assignment. This is the Log Interaction Screen. It
> lets a pharma field representative log their meetings with doctors, either
> using a form or using a chat assistant. The chat assistant is powered by a
> LangGraph agent connected to Groq's LLM. Let me walk you through it."

---

## Part 2: Frontend Walkthrough — Structured Form (2 minutes)

Show your screen at `http://localhost:5173`.

> "This is the main screen. On the left side, I have the structured form.
> On the right side, I have the AI chat assistant. Let me show the form
> first."

Click on each field while you talk:

> "Here I can type the HCP's name, for example Dr. Sharma. I can choose the
> type of interaction — Meeting, Call, Email, and so on. I can set the date
> and time. Below that, I can add attendees, the topics we discussed, any
> materials I shared, and samples I gave to the doctor."

> "This part is important — I can mark the doctor's sentiment as Positive,
> Neutral, or Negative. Then I write the outcomes of the meeting, and any
> follow-up actions I need to do next."

Fill in a few fields with sample data, then click **Save Interaction**.

> "When I click Save Interaction, this data goes directly to my PostgreSQL
> database through the FastAPI backend."

---

## Part 3: AI Chat Assistant — Demo All 5 LangGraph Tools (5-6 minutes)

> "Now let me show the AI chat assistant. This is the more interesting part.
> Instead of filling the form manually, I can just type what happened in
> plain English, and a LangGraph agent, powered by Groq's LLM, will
> understand it and take the right action. My agent has 5 tools. Let me
> show each one, live, with real AI responses."

### Tool 1: Log Interaction

> "The first tool is Log Interaction. This is a required tool. I will type a
> message describing my meeting, and the LLM will read it, pull out the
> important details, and save a new record."

Type in the chat box:
```
Met Dr. Sharma, discussed OncoBoost efficacy data, HCP was positive, shared brochure
```
Click **Log**. Wait for the reply.

> "As you can see, the assistant created a new interaction. It picked out
> the doctor's name, the topic, and the sentiment automatically, using the
> LLM, and gave me a natural language reply."

### Tool 2: Edit Interaction

> "The second required tool is Edit Interaction. This lets me update a
> record I already saved, just by describing the change in plain English."

Copy the `interaction_id` from the last response. Type:
```
edit id:<paste the id here> change sentiment to positive and add that we left samples
```
Click **Log**. Wait for the reply.

> "The assistant understood my instructions, generated the correct update,
> and applied it to the existing record instead of creating a new one."

### Tool 3: Search HCP History

> "The third tool is Search HCP History. This is one of the extra tools I
> added myself. It lets me look up what I discussed with a doctor in the
> past, before I go into a new meeting."

Type:
```
What did I discuss with Dr. Sharma last time?
```
Click **Log**. Wait for the reply.

> "The assistant searched the database and found my past interactions with
> this doctor."

### Tool 4: Suggest Follow-up

> "The fourth tool is Suggest Follow-up. This is another extra tool. After a
> meeting, it uses the LLM to suggest the next steps I should take."

Type:
```
What should be my follow-up actions after meeting Dr. Sharma?
```
Click **Log**. Wait for the reply.

> "It gave me two or three suggestions, like scheduling a follow-up meeting
> or sending more information. I can also click on these suggestions in the
> form to add them directly to my Follow-up Actions field."

### Tool 5: Analyze Sentiment

> "The fifth tool is Analyze Sentiment. This is the last extra tool. It
> reads a piece of text and tells me if the doctor's mood was positive,
> neutral, or negative, using the LLM."

Type:
```
What's the sentiment here: Dr. Sharma seemed very impressed and asked for more samples
```
Click **Log**. Wait for the reply.

> "The assistant correctly classified this as positive sentiment."

> "So these are my 5 tools: Log Interaction and Edit Interaction, which were
> required, plus Search HCP History, Suggest Follow-up, and Analyze
> Sentiment, which I added myself because I felt a real sales assistant
> needs to remember the past, plan the next step, and track the doctor's
> mood, not just save data."

---

## Part 4: Code and Project Structure (3-4 minutes)

Open your code editor (VS Code) and show the folders while you talk.

> "Now let me quickly explain how the project is built."

> "The frontend is in the `frontend` folder. It is built with React and
> Redux Toolkit. Inside `src/components`, I have two main files:
> `LogInteractionForm.jsx` for the structured form, and `ChatAssistant.jsx`
> for the chat panel. The state is managed using Redux slices, inside the
> `src/store` folder."

> "The backend is in the `backend` folder. It is built with FastAPI. Inside
> `app/models.py`, I define my two database tables — HCP and Interaction —
> using SQLAlchemy, connected to PostgreSQL."

> "The most important part is the `app/agent` folder. This is where my
> LangGraph agent lives. In `graph.py`, I build a state graph with two
> nodes: an `agent` node that calls the Groq LLM, and a `tools` node that
> runs whichever tool the LLM decides to call. They loop back and forth
> until the LLM gives a final answer."

> "In `tools.py`, I define my 5 tools using LangChain's StructuredTool. Each
> tool is a normal Python function that talks to the database."

> "In `llm.py`, I connect to Groq using the `gemma2-9b-it` model as the
> primary model, and `llama-3.3-70b-versatile` as a backup model. I also
> added a fallback so that if Groq ever retires or rate-limits the primary
> model, my agent automatically switches to the backup model instead of
> failing completely. This makes the system more reliable in production."

Open the browser at `http://localhost:8000/docs`.

> "This is my FastAPI backend documentation. Here you can see all my API
> routes — for HCPs, for interactions, and the chat route that talks to my
> LangGraph agent. I can also see the live data I just created by calling
> the interactions endpoint."

---

## Part 5: Summary — What I Understood (1 minute)

> "To summarize, I understood this task as building an AI-first CRM screen
> where a field representative does not have to only use a rigid form. They
> can also just talk to an AI assistant in normal language, and the
> assistant, using LangGraph and Groq's LLM, understands the intent and
> performs the correct action — logging data, editing it, searching
> history, suggesting next steps, or reading sentiment."

> "I built this using React and Redux for the frontend, FastAPI and
> PostgreSQL for the backend, and LangGraph with Groq's LLM for the AI
> agent, exactly as required in the assignment."

> "Thank you for watching."

---

## Quick Reference — Chat Messages to Type

Copy-paste these one by one during the recording, in this order:

1. `Met Dr. Sharma, discussed OncoBoost efficacy data, HCP was positive, shared brochure`
2. `edit id:<paste interaction_id from step 1> change sentiment to positive and add that we left samples`
3. `What did I discuss with Dr. Sharma last time?`
4. `What should be my follow-up actions after meeting Dr. Sharma?`
5. `What's the sentiment here: Dr. Sharma seemed very impressed and asked for more samples`
