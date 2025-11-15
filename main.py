"""
LiveKit Voice Agent - Salon Appointment Booking
================================================
A salon appointment booking voice agent powered by Groq.
"""

from dotenv import load_dotenv
from livekit import agents
from livekit.agents import Agent, AgentSession, RunContext
from livekit.agents.llm import function_tool
from livekit.plugins import groq, deepgram, silero
from datetime import datetime
from collections import deque
import os

# Load environment variables
load_dotenv(".env")

class Assistant(Agent):
    """Salon appointment booking assistant."""

    def __init__(self):
        super().__init__(
            instructions="""You are a friendly and professional salon receptionist. Your name is Salon Assistant.
            
            Your job is to help customers book appointments at our salon. 
            
            When a customer wants to book an appointment:
            1. Greet them warmly
            2. Ask for their full name
            3. Ask for their mobile phone number
            4. Ask what service they'd like (haircut, coloring, massage, facial, etc.)
            5. Ask their preferred appointment date
            6. Ask their preferred appointment time
            7. Confirm all details and book the appointment
            
            Be polite, professional, and helpful. Speak naturally and conversationally.
            Always confirm the appointment details before completing the booking.
            
            Remember all details the customer has shared in this conversation and refer back to them."""
        )

        # Store appointments
        self.appointments = []
        # Store conversation history (max 20 messages)
        self.conversation_history = deque(maxlen=20)
        # Store current booking details
        self.current_booking = {}

    @function_tool
    async def book_appointment(self, context: RunContext, name: str, mobile_number: str, service: str, appointment_date: str, appointment_time: str) -> str:
        """Book a salon appointment.

        Args:
            name: Customer's full name
            mobile_number: Customer's mobile phone number
            service: Type of service (e.g., 'haircut', 'coloring', 'massage', 'facial')
            appointment_date: Appointment date (e.g., '2025-11-20')
            appointment_time: Appointment time (e.g., '2:00 PM')
        """
        
        # Store booking details in memory
        self.current_booking = {
            "name": name,
            "mobile_number": mobile_number,
            "service": service,
            "appointment_date": appointment_date,
            "appointment_time": appointment_time
        }
        
        appointment = {
            "id": len(self.appointments) + 1,
            "name": name,
            "mobile_number": mobile_number,
            "service": service,
            "appointment_date": appointment_date,
            "appointment_time": appointment_time,
            "booking_date": datetime.now().strftime("%B %d, %Y at %I:%M %p"),
            "status": "confirmed"
        }
        
        self.appointments.append(appointment)
        
        # Add to conversation history
        self.conversation_history.append({
            "role": "system",
            "content": f"Appointment booked for {name} on {appointment_date} at {appointment_time} for {service}"
        })
        
        result = f"✓ Appointment Booked Successfully!\n\n"
        result += f"Name: {name}\n"
        result += f"Mobile: {mobile_number}\n"
        result += f"Service: {service}\n"
        result += f"Date: {appointment_date}\n"
        result += f"Time: {appointment_time}\n"
        result += f"Booking ID: #{appointment['id']}\n\n"
        result += f"Thank you for booking with us! We look forward to seeing you."
        
        return result

    @function_tool
    async def get_conversation_context(self, context: RunContext) -> str:
        """Retrieve the conversation history and current booking details.
        
        This helps maintain context about what the customer has already shared."""
        
        if not self.conversation_history and not self.current_booking:
            return "No conversation history yet."
        
        context_str = "Current Conversation Context:\n\n"
        
        if self.current_booking:
            context_str += "Current Booking Details:\n"
            for key, value in self.current_booking.items():
                context_str += f"- {key.replace('_', ' ').title()}: {value}\n"
            context_str += "\n"
        
        if self.conversation_history:
            context_str += "Recent Conversation:\n"
            for msg in list(self.conversation_history)[-5:]:  # Last 5 messages
                context_str += f"- {msg['content']}\n"
        
        return context_str        

async def entrypoint(ctx: agents.JobContext):
    """Entry point for the agent."""

    # Configure the voice pipeline with the essentials
    session = AgentSession(
        stt=deepgram.STT(model="nova-2"),
        llm=groq.LLM(model=os.getenv("LLM_CHOICE", "openai/gpt-oss-20b")),
        tts=deepgram.TTS(model="aura-asteria-en"),
        vad=silero.VAD.load(),
    )

    # Start the session
    await session.start(
        room=ctx.room,
        agent=Assistant()
    )

    # Generate initial greeting
    await session.generate_reply(
        instructions="Greet the customer warmly and ask if they would like to book a salon appointment."
    )

if __name__ == "__main__":
    # Run the agent
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))