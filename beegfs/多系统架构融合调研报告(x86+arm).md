#### 一、结论
1. 所有服务（管理、元数据、存储）均无法跨架构连接，服务启动，但是无法使用
2. beegfs 客户端无法跨架构连接，服务无法启动
3. beegfs csi 现象与客户端一致

#### 二、现象
客户端连接时日志
```
(1) Apr08 02:27:52 Main [App] >> BeeGFS Helper Daemon Version: 7.2.10
(1) Apr08 02:27:52 Main [App] >> Client log messages will be prefixed with an asterisk (*) symbol.
(2) Apr08 02:27:52 Main [App] >> Usable NICs: eth0(TCP)
(2) Apr08 02:27:55 Worker2 [AuthenticateChannel incoming] >> Peer sent wrong authentication: 127.0.0.1:59416
(2) Apr08 02:27:57 Worker2 [AuthenticateChannel incoming] >> Peer sent wrong authentication: 127.0.0.1:59418
(2) Apr08 02:27:58 DirectWorker1 [AuthenticateChannel incoming] >> Peer sent wrong authentication: 127.0.0.1:59420
(2) Apr08 02:27:58 Worker2 [AuthenticateChannel incoming] >> Peer sent wrong authentication: 127.0.0.1:59422
(3) Apr08 02:27:58 *mount(23413) [DatagramListener (init sock)] >> Listening for UDP datagrams: Port 8004
(1) Apr08 02:27:58 *mount(23413) [App_logInfos] >> BeeGFS Client Version: 7.2.10
(2) Apr08 02:27:58 *mount(23413) [App_logInfos] >> ClientID: 5B75-66138E6E-node3
(2) Apr08 02:27:58 *mount(23413) [App_logInfos] >> Usable NICs: eth0(TCP)
(3) Apr08 02:27:58 *beegfs_XNodeSyn(23415) [NodeConn (acquire stream)] >> Connected: beegfs-helperd@127.0.0.1:8006 (protocol: TCP)
(2) Apr08 02:27:58 *beegfs_DGramLis(23414) [Heartbeat incoming] >> New node: beegfs-mgmtd single [ID: 1];
(3) Apr08 02:27:58 *beegfs_XNodeSyn(23415) [Init] >> Management node found. Downloading node groups...
(3) Apr08 02:27:58 *beegfs_XNodeSyn(23415) [NodeConn (acquire stream)] >> Connected: beegfs-mgmtd@192.168.25.68:8008 (protocol: TCP)
(2) Apr08 02:27:58 *beegfs_XNodeSyn(23415) [Messaging (RPC)] >> Receive failed from beegfs-mgmtd single [ID: 1] @ 192.168.25.68:8008 (recv result: 0)
(2) Apr08 02:27:58 *beegfs_XNodeSyn(23415) [Messaging (RPC)] >> Receive failed from beegfs-mgmtd single [ID: 1] @ 192.168.25.68:8008 (recv result: 0)
(2) Apr08 02:27:58 *beegfs_XNodeSyn(23415) [Messaging (RPC)] >> Receive failed from beegfs-mgmtd single [ID: 1] @ 192.168.25.68:8008 (recv result: 0)
(2) Apr08 02:27:58 *beegfs_XNodeSyn(23415) [Messaging (RPC)] >> Receive failed from beegfs-mgmtd single [ID: 1] @ 192.168.25.68:8008 (recv result: 0)
(2) Apr08 02:27:58 *beegfs_XNodeSyn(23415) [Messaging (RPC)] >> Receive failed from beegfs-mgmtd single [ID: 1] @ 192.168.25.68:8008 (recv result: 0)
(2) Apr08 02:27:58 *beegfs_XNodeSyn(23415) [Messaging (RPC)] >> Receive failed from beegfs-mgmtd single [ID: 1] @ 192.168.25.68:8008 (recv result: 0)
(2) Apr08 02:27:58 *beegfs_XNodeSyn(23415) [Messaging (RPC)] >> Receive failed from beegfs-mgmtd single [ID: 1] @ 192.168.25.68:8008 (recv result: 0)
(2) Apr08 02:27:58 *beegfs_XNodeSyn(23415) [Messaging (RPC)] >> Receive failed from beegfs-mgmtd single [ID: 1] @ 192.168.25.68:8008 (recv result: 0)
(2) Apr08 02:27:58 *beegfs_XNodeSyn(23415) [Messaging (RPC)] >> Receive failed from beegfs-mgmtd single [ID: 1] @ 192.168.25.68:8008 (recv result: 0)
(2) Apr08 02:27:58 *beegfs_XNodeSyn(23415) [Messaging (RPC)] >> Receive failed from beegfs-mgmtd single [ID: 1] @ 192.168.25.68:8008 (recv result: 0)
(3) Apr08 02:27:58 *beegfs_XNodeSyn(23415) [Init] >> Node registration...
(2) Apr08 02:27:58 *beegfs_XNodeSyn(23415) [Messaging (RPC)] >> Receive failed from beegfs-mgmtd single [ID: 1] @ 192.168.25.68:8008 (recv result: 0)
(3) Apr08 02:27:58 *beegfs_XNodeSyn(23415) [Messaging (RPC)] >> Retrying communication with node: beegfs-mgmtd single [ID: 1]
(2) Apr08 02:27:58 *beegfs_XNodeSyn(23415) [Messaging (RPC)] >> Receive failed from beegfs-mgmtd single [ID: 1] @ 192.168.25.68:8008 (recv result: 0)
(1) Apr08 02:27:58 *beegfs_XNodeSyn(23415) [Registration] >> Node registration failed. Management node offline? Will keep on trying...
(3) Apr08 02:27:58 *beegfs_XNodeSyn(23415) [Init] >> Init complete.
(0) Apr08 02:27:58 *mount(23413) [Stat root dir] >> Unable to proceed without a working root metadata node
(0) Apr08 02:27:58 *mount(23413) [Mount sanity check] >> Retrieval of root directory entry failed. Are all metadata servers running and registered at the management daemon? (Error: Unknown node)
(2) Apr08 02:27:58 *mount(23413) [App (stop components)] >> Stopping components...
(2) Apr08 02:28:00 *mount(23413) [App (wait for component termination)] >> Still waiting for this component to stop: beegfs_AckMgr
(2) Apr08 02:28:00 *mount(23413) [App (wait for component termination)] >> Component stopped: beegfs_AckMgr
(1) Apr08 02:28:00 *mount(23413) [App (stop)] >> All components stopped.

```
