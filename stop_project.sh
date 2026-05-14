#!/bin/bash

kill_session_if_exists() {
    session_name=$1
    if tmux has-session -t $session_name 2>/dev/null; then
        tmux select-pane -t $session_name.0
        tmux send-keys -t $session_name C-d
        sleep 1
        tmux select-pane -t $session_name.1
        tmux send-keys -t $session_name C-c
        sleep 1
        tmux select-pane -t $session_name.2
        tmux send-keys -t $session_name C-c
        sleep 1
        tmux kill-session -t $session_name
    fi
}

kill_session_if_exists "main_view"
