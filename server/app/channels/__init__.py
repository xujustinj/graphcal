"""Channel client protocols.

A channel is a named source or sink (chat, Discord, Instagram, a folder watcher).
It talks to GraphCal only through a natural-language client or a structured
client. Files a channel stores in GraphCal go to GraphFS, which is the blob
store plus graph-shaped views — not a channel. See docs/architecture.md.
"""
