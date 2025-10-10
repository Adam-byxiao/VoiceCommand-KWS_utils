from kws_utils.data_generator.noise_augmenter import NoiseAugmenter, AugmentationConfig

# 创建禁用所有增强的配置
config = AugmentationConfig(
    enable_noise=False,
    enable_rir=False,
    enable_speed_change=False,
    enable_pitch_shift=False,
    enable_compression=False,
    noise_prob=0.0,
    rir_prob=0.0,
    speed_change_prob=0.0
)

augmenter = NoiseAugmenter(config)
branches = augmenter.get_augmentation_branches()

print(f'禁用所有增强后的分支数: {len(branches)}')
for i, branch in enumerate(branches):
    print(f'{i+1}. {branch["name"]}: {branch["description"]}')