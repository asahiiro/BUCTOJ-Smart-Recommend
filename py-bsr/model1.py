import torch
import torch.nn as nn

class MultiHeadAttention(nn.Module):
    """多头注意力机制"""
    def __init__(self, hidden_dim, num_heads):
        super(MultiHeadAttention, self).__init__()
        assert hidden_dim % num_heads == 0, "hidden_dim 必须能被 num_heads 整除"
        self.num_heads = num_heads
        self.head_dim = hidden_dim // num_heads

        # 定义线性变换层
        self.query = nn.Linear(hidden_dim, hidden_dim)
        self.key = nn.Linear(hidden_dim, hidden_dim)
        self.value = nn.Linear(hidden_dim, hidden_dim)
        self.fc_out = nn.Linear(hidden_dim, hidden_dim)

    def forward(self, x):
        batch_size, seq_len, hidden_dim = x.shape

        # 线性变换，生成 Q, K, V
        Q = self.query(x)
        K = self.key(x)
        V = self.value(x)

        # 调整形状以适应多头注意力
        Q = Q.view(batch_size, seq_len, self.num_heads, self.head_dim).transpose(1, 2)
        K = K.view(batch_size, seq_len, self.num_heads, self.head_dim).transpose(1, 2)
        V = V.view(batch_size, seq_len, self.num_heads, self.head_dim).transpose(1, 2)

        # 计算注意力得分
        energy = torch.matmul(Q, K.transpose(-2, -1)) / (self.head_dim ** 0.5)
        attention = torch.softmax(energy, dim=-1)

        # 整合多头注意力输出
        out = torch.matmul(attention, V)
        out = out.transpose(1, 2).contiguous().view(batch_size, seq_len, hidden_dim)

        # 最终线性层
        out = self.fc_out(out)
        return out

class EERNNAWithAttention(nn.Module):
    """结合LSTM和多头注意力机制的推荐模型"""
    def __init__(self, input_dim, hidden_dim, output_dim, num_layers=3, num_heads=4):
        super(EERNNAWithAttention, self).__init__()
        self.input_dim = input_dim  # 添加这个属性
        # 双向LSTM
        self.lstm = nn.LSTM(input_dim, hidden_dim, batch_first=True, num_layers=num_layers, bidirectional=True)
        # 多头注意力机制
        self.attention = MultiHeadAttention(hidden_dim * 2, num_heads)  # *2 是因为双向LSTM
        # 全连接层
        self.fc = nn.Linear(hidden_dim * 2, output_dim)

    def forward(self, x, weights):
         # 确保输入维度正确
        current_dim = x.size(-1)
        if current_dim != self.input_dim:
            print(f"🔄 自动调整维度: 期望 {self.input_dim}, 实际 {current_dim}")
            if current_dim > self.input_dim:
                # 截取前 input_dim 个特征
                x = x[:, :, :self.input_dim]
            else:
                # 用0填充
                batch_size, seq_len, _ = x.shape
                padding = torch.zeros(batch_size, seq_len, self.input_dim - current_dim).to(x.device)
                x = torch.cat([x, padding], dim=-1)
                
        # LSTM 前向传播
        h_lstm, _ = self.lstm(x)

        # 应用多头注意力机制
        attn_output = self.attention(h_lstm)

        # 残差连接
        attn_output += h_lstm

        # 池化获得固定长度表示
        pooled_output = torch.sum(attn_output, dim=1)

        # 全连接层输出
        out = self.fc(pooled_output)
        return torch.sigmoid(out)