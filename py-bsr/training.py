import torch.optim as optim
import torch.nn as nn
import torch
from model1 import EERNNAWithAttention
from config import device
from torch.utils.data import DataLoader, Dataset

class UserSubmissionDataset(Dataset):
    """用户提交数据集（含真实标签）"""
    def __init__(self, processed_data):
        self.processed_data = processed_data  # 格式：[topic_idx, result, weight, rating, is_correct（真实标签）]

    def __len__(self):
        return len(self.processed_data)

    def __getitem__(self, idx):
        # 提取单条数据：特征（前4列）+ 真实标签（最后1列）
        data = self.processed_data[idx]
        features = torch.tensor(data[:4], dtype=torch.float32)  # 模型输入特征
        label = torch.tensor(data[4], dtype=torch.float32)      # 真实标签（0.0/1.0）
        return features, label  # 返回（特征，标签）对

def train_model(processed_data, num_epochs=5):
    """
    基于用户真实做题结果训练模型（上线可用版）
    标签来源：user_problem_record 表的 is_correct 字段（1.0=AC，0.0=未AC）
    """
    # 1. 过滤无效数据（无标签或标签异常的记录）
    valid_data = []
    for data in processed_data:
        # 确保最后一列是标签，且标签在0.0-1.0范围内
        if len(data) >= 5 and isinstance(data[4], (int, float)) and 0.0 <= data[4] <= 1.0:
            valid_data.append(data)
    if not valid_data:
        print("⚠️ 无有效训练数据（无真实标签），返回默认模型")
        return EERNNAWithAttention(input_dim=4, hidden_dim=128, output_dim=1).to(device)
    print(f"🔧 有效训练数据：{len(valid_data)}条（均含真实标签）")

    # 2. 创建数据集和数据加载器
    dataset = UserSubmissionDataset(valid_data)
    # 批量大小32（平衡速度与内存），打乱数据增强泛化能力
    dataloader = DataLoader(dataset, batch_size=32, shuffle=True)

    # 3. 初始化模型、损失函数、优化器（输入维度=4，与特征数量一致）
    model = EERNNAWithAttention(input_dim=4, hidden_dim=128, output_dim=1).to(device)
    criterion = nn.BCELoss()  # 二分类交叉熵（适配标签0.0/1.0和模型输出sigmoid概率）
    optimizer = optim.Adam(model.parameters(), lr=0.001)  # 稳定的Adam优化器

    # 4. 完整训练循环（基于真实标签）
    print(f"🔧 开始模型训练：设备={device}，批次大小=32，训练轮次={num_epochs}")
    for epoch in range(num_epochs):
        model.train()  # 训练模式（启用Dropout等）
        total_loss = 0.0

        for batch_features, batch_labels in dataloader:
            # 数据移到指定设备
            batch_features = batch_features.to(device)
            batch_labels = batch_labels.to(device)

            # 梯度下降流程
            optimizer.zero_grad()  # 清空梯度
            # 提取权重特征（第2列：weight，用于模型注意力机制）
            weights = batch_features[:, 2].unsqueeze(1)
            # 模型前向传播（输入需添加序列维度：[batch_size, 1, input_dim]）
            outputs = model(batch_features.unsqueeze(1), weights)
            outputs = outputs.squeeze()  # 压缩维度：[batch_size]，与标签对齐

            # 计算真实标签的损失（核心：用用户做题结果替代模拟标签）
            loss = criterion(outputs, batch_labels)
            loss.backward()  # 反向传播
            optimizer.step()  # 更新参数

            total_loss += loss.item() * batch_features.size(0)  # 累计批次损失

        # 打印每轮训练信息（监控收敛情况）
        avg_loss = total_loss / len(dataset)
        print(f"   📊 训练轮次 [{epoch+1}/{num_epochs}] | 平均损失: {avg_loss:.4f}")

        # 每2轮打印一次预测示例（验证模型学习效果）
        if (epoch + 1) % 2 == 0:
            model.eval()
            with torch.no_grad():
                # 取前5个样本的预测结果
                sample_features = batch_features[:5].unsqueeze(1)
                sample_weights = sample_features[:, :, 2].unsqueeze(1)
                sample_outputs = model(sample_features, sample_weights).squeeze()
                sample_labels = batch_labels[:5]
                print(f"   📌 前5个样本：真实标签={sample_labels.cpu().numpy().round(0)} | 预测概率={sample_outputs.cpu().numpy().round(4)}")
            model.train()

    print("✅ 模型训练完成（基于用户真实做题结果）")
    return model