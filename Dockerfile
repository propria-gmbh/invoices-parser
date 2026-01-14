FROM python:3.9-slim
    
WORKDIR /app
    
COPY requirements.txt .
    
RUN pip install --no-cache-dir -r requirements.txt
    
COPY . .
    
# Environment variables
ENV PYTHONUNBUFFERED=1
ENV RUNNING_IN_CLOUD=true
ENV USE_FIRESTORE=true
    
# Expose Streamlit port
EXPOSE 8080
    
# Command to run Streamlit
CMD ["streamlit", "run", "app.py", "--server.port=8080", "--server.address=0.0.0.0"]
