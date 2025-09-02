# Browser Automation FastAPI Server

A production-ready FastAPI server for concurrent browser automation using browser-use and Xpra displays.

## Features

- 🚀 **Concurrent Tasks**: Up to 10 simultaneous browser automation tasks
- 🖥️ **Xpra Integration**: Each task runs in its own display
- 🔄 **Auto-cleanup**: Resources automatically freed after task completion
- 📊 **Real-time Monitoring**: Task status and progress tracking
- � **Docker Ready**: Containerized deployment
- 🔧 **Production Ready**: Systemd service and multi-worker support

## Quick Start

### Local Development

```bash
# Setup virtual environment
chmod +x setup_venv.sh
./setup_venv.sh

# Copy environment file and configure
cp .env.example .env
# Edit .env with your Azure OpenAI credentials

# Start the server
chmod +x start_server.sh
./start_server.sh
```

### Server Deployment

```bash
# Install server dependencies
chmod +x install_server_deps.sh
./install_server_deps.sh

# Configure environment
cp .env.example .env
# Edit .env with your credentials

# Start as systemd service
sudo systemctl enable browser-automation
sudo systemctl start browser-automation
```

### Docker Deployment

```bash
# Copy environment file
cp .env.example .env
# Edit .env with your credentials

# Start with Docker Compose
docker-compose up -d
```

## API Usage

### Start a Task
```bash
curl -X POST http://localhost:8000/api/execute-task \
  -H "Content-Type: application/json" \
  -d '{"task": "open google and search for AI automation"}'
```

### Check Task Status
```bash
curl http://localhost:8000/tasks/task_1
```

### View All Tasks
```bash
curl http://localhost:8000/tasks
```

### Cleanup Completed Tasks
```bash
curl -X POST http://localhost:8000/cleanup-all
```

## Server Management

### View Service Status
```bash
sudo systemctl status browser-automation
```

### View Logs
```bash
sudo journalctl -u browser-automation -f
```

### Restart Service
```bash
sudo systemctl restart browser-automation
```

## Configuration

### Environment Variables

- `AZURE_OPENAI_API_KEY`: Your Azure OpenAI API key
- `AZURE_OPENAI_ENDPOINT`: Azure OpenAI endpoint URL
- `AZURE_OPENAI_DEPLOYMENT`: Deployment name
- `HOST`: Server host (default: 0.0.0.0)
- `PORT`: Server port (default: 8000)
- `WORKERS`: Number of worker processes (default: 4)

### Firewall Configuration

Make sure these ports are open:
- `8000`: FastAPI server
- `20104-20113`: Xpra displays (for 10 concurrent tasks)

## Monitoring

### API Endpoints
- `GET /`: Server info
- `GET /status`: Detailed server status
- `GET /docs`: Interactive API documentation

### Task Management
- `POST /api/execute-task`: Execute a new task
- `GET /tasks`: List all tasks
- `GET /tasks/{task_id}`: Get specific task status
- `POST /tasks/{task_id}/cleanup`: Cleanup specific task
- `POST /cleanup-all`: Cleanup all completed tasks

## Troubleshooting

### Common Issues

1. **Xpra not starting**: Ensure Xpra is installed and displays are available
2. **Browser not showing**: Check DISPLAY environment variable
3. **Port conflicts**: Ensure ports 20104-20113 are available

### Logs
```bash
# Service logs
sudo journalctl -u browser-automation -f

# Docker logs
docker-compose logs -f
```

## Production Considerations

- Use a reverse proxy (nginx) for SSL termination
- Set up log rotation
- Monitor resource usage
- Configure automatic backups
- Set up health checks
- Use a process manager (systemd/docker)

## License

This project follows the same license as the browser-use project.
