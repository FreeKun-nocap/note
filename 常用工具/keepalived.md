### 一、简介
对于集群来说，往往需要一个ip，可以在其中一个节点故障时，自动漂移到健康的节点。

### 二、主节点
```
! Configuration File for keepalived

global_defs {
   router_id node1
}

vrrp_instance RGW1 {
    state MASTER
    interface enp134s0f0
    virtual_router_id 1
    priority 100
    advert_int 1
    authentication {
        auth_type PASS
        auth_pass 1111
    }
    virtual_ipaddress {
        10.32.1.173  # vip
    }
}
```

### 从节点
```
! Configuration File for keepalived

global_defs {
   router_id node1
}

vrrp_instance RGW1 {
    state BACKUP
    interface enp134s0f0
    virtual_router_id 1
    priority 99
    advert_int 1
    authentication {
        auth_type PASS
        auth_pass 1111
    }
    virtual_ipaddress {
        10.32.1.173
    }
}

```