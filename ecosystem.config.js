module.exports = {
  apps: [
    {
      name: "sapi-server",
      cwd: "/root/ServerSAPI_Python",
      script: "server.py",
      interpreter: "/root/ServerSAPI_Python/.venv/bin/python",
      exec_mode: "fork",
      autorestart: true,
      watch: false,
      max_restarts: 10,
      min_uptime: "5s",
      env: {
        PYTHONUNBUFFERED: "1",
      },
    },
    {
      name: "sapi-worker",
      cwd: "/root/ServerSAPI_Python",
      script: "worker.py",
      interpreter: "/root/ServerSAPI_Python/.venv/bin/python",
      exec_mode: "fork",
      autorestart: true,
      watch: false,
      max_restarts: 10,
      min_uptime: "5s",
      env: {
        PYTHONUNBUFFERED: "1",
      },
    },
  ],
};
