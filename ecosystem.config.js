module.exports = {
  apps: [
    {
      name: "yunqibao-backend",
      cwd: "/root/apps/yunqibao/backend",
      script: "java",
      args: "-jar target/yunqibao.jar --server.port=9677",
      env_file: "/root/apps/yunqibao/.env",
      watch: false,
      autorestart: true,
      max_restarts: 999,
      restart_delay: 3000,
      exp_backoff_restart_delay: 1000
    },
    {
      name: "yunqibao-frontend",
      cwd: "/root/apps/yunqibao/frontend",
      script: "npm",
      args: "start",
      env: {
        PORT: "3000"
      },
      watch: false,
      autorestart: true,
      max_restarts: 999,
      restart_delay: 3000,
      exp_backoff_restart_delay: 1000
    },
    {
      name: "yunqibao-rag",
      cwd: "/root/apps/yunqibao/backend/src/main/resources/py",
      script: "python3",
      args: "app.py",
      env_file: "/root/apps/yunqibao/.env",
      watch: false,
      autorestart: true,
      max_restarts: 999,
      restart_delay: 3000,
      exp_backoff_restart_delay: 1000
    },
    {
      name: "yunqibao-admin",
      cwd: "/root/apps/yunqibao/admin-app",
      script: "python3",
      args: "app.py",
      env_file: "/root/apps/yunqibao/.env",
      watch: false,
      autorestart: true,
      max_restarts: 999,
      restart_delay: 3000,
      exp_backoff_restart_delay: 1000
    }
  ]
};
