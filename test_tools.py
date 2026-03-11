#!/usr/bin/env python3
import asyncio
import subprocess
import json
import sys

async def test_mcp_server():
    """测试MCP服务器"""
    # 启动服务器
    process = await asyncio.create_subprocess_exec(
        "node", "dist/index.js",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    
    # 等待服务器启动
    await asyncio.sleep(2)
    
    # 发送初始化请求
    init_request = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "clientInfo": {"name": "test", "version": "1.0.0"}
        }
    }
    
    process.stdin.write((json.dumps(init_request) + "\n").encode())
    await process.stdin.drain()
    
    # 读取初始化响应
    response = await process.stdout.readline()
    print(f"初始化响应: {response.decode()}")
    
    # 发送tools/list请求
    tools_request = {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/list",
        "params": {}
    }
    
    process.stdin.write((json.dumps(tools_request) + "\n").encode())
    await process.stdin.drain()
    
    # 读取tools/list响应 - 可能需要多次读取
    response_data = b""
    while True:
        chunk = await asyncio.wait_for(process.stdout.read(4096), timeout=30)
        if not chunk:
            break
        response_data += chunk
        # 检查是否是完整的JSON
        try:
            json.loads(response_data.decode())
            break
        except json.JSONDecodeError:
            continue
    
    try:
        response = json.loads(response_data.decode())
        if "result" in response and "tools" in response["result"]:
            tools = response["result"]["tools"]
            print(f"✅ 成功获取到 {len(tools)} 个工具")
            for tool in tools[:5]:  # 只显示前5个
                print(f"   - {tool['name']}: {tool['description'][:50]}...")
            if len(tools) > 5:
                print(f"   ... 还有 {len(tools) - 5} 个工具")
            return True
        else:
            print(f"❌ 响应格式错误: {response}")
            return False
    except Exception as e:
        print(f"❌ 解析响应失败: {e}")
        print(f"响应数据长度: {len(response_data)}")
        return False
    finally:
        process.terminate()
        await process.wait()

if __name__ == "__main__":
    success = asyncio.run(test_mcp_server())
    sys.exit(0 if success else 1)