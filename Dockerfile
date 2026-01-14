# Use an official Python runtime as a parent image
FROM python:3.13-slim

# Set the working directory in the container
WORKDIR /app

# Install system dependencies if needed (e.g. for build tools)
# RUN apt-get update && apt-get install -y gcc && rm -rf /var/lib/apt/lists/*

# Copy the current directory contents into the container at /app
COPY . /app

# Install any needed packages specified in pyproject.toml
RUN pip install --no-cache-dir -e .

# Make port 8000 available to the world outside this container
EXPOSE 8000

# Environment variable to select server variant
# Options: server (SSE only), server_streamable (Streamable HTTP only), server_combined (both)
ENV MCP_SERVER_MODULE=server_combined

# Run server when the container launches
CMD ["sh", "-c", "python -m mcp_server.${MCP_SERVER_MODULE}"]
