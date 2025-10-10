from kws_utils.data_generator.noise_augmenter import NoiseAugmenter, AugmentationConfig

config = AugmentationConfig()
augmenter = NoiseAugmenter(config)
branches = augmenter.get_augmentation_branches()

print(f'总分支数: {len(branches)}')
for i, branch in enumerate(branches):
    print(f'{i+1}. {branch["name"]}: {branch["description"]}')