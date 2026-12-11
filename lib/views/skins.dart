import 'package:fl_clash/common/common.dart';
import 'package:fl_clash/enum/enum.dart';
import 'package:fl_clash/models/models.dart';
import 'package:fl_clash/providers/config.dart';
import 'package:fl_clash/ui/icons/icons.dart';
import 'package:fl_clash/widgets/widgets.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:prism_ui/prism_ui.dart';

/// A skin names a whole set of theme properties, so one tap retunes the app
/// instead of five separate switches.
class SkinPreset {
  const SkinPreset({
    required this.name,
    required this.color,
    this.colorStyle = ColorStyle.vivid,
    this.pureBlack = false,
    this.liquidGlass = LiquidGlassMode.none,
    this.sidebarBlur = false,
  });

  final String name;

  /// Null follows the system accent color.
  final int? color;
  final ColorStyle colorStyle;
  final bool pureBlack;
  final LiquidGlassMode liquidGlass;
  final bool sidebarBlur;

  bool matches(ThemeProps props) {
    return props.primaryColor == color &&
        props.colorStyle == colorStyle &&
        props.pureBlack == pureBlack &&
        props.liquidGlass == liquidGlass &&
        props.sidebarBlur == sidebarBlur;
  }
}

const followSystemSkin = SkinPreset(name: '跟随系统', color: null);

const skinPresets = <SkinPreset>[
  SkinPreset(name: 'Aou 原色', color: 0xFF6C4BF6),
  SkinPreset(name: '极光青', color: 0xFF00B3A4),
  SkinPreset(
    name: '深海蓝',
    color: 0xFF2F6BFF,
    liquidGlass: LiquidGlassMode.standard,
  ),
  SkinPreset(name: '落日橙', color: 0xFFFF6A3D),
  SkinPreset(name: '樱花粉', color: 0xFFF2568E, colorStyle: ColorStyle.soft),
  SkinPreset(name: '松林绿', color: 0xFF2F9E6B, colorStyle: ColorStyle.soft),
  SkinPreset(
    name: '暗夜紫',
    color: 0xFF7C5CFF,
    pureBlack: true,
    liquidGlass: LiquidGlassMode.standard,
  ),
  SkinPreset(
    name: '雾灰',
    color: 0xFF7A8089,
    colorStyle: ColorStyle.monochrome,
    pureBlack: true,
  ),
];

class SkinView extends StatelessWidget {
  const SkinView({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      title: '皮肤',
      body: ListView(
        padding: EdgeInsets.only(
          top: context.appBarInset,
          bottom: 32 + context.bottomInset,
        ),
        children: const [SkinSection()],
      ),
    );
  }
}

class SkinSection extends ConsumerWidget {
  const SkinSection({super.key});

  void _apply(WidgetRef ref, SkinPreset preset) {
    ref.read(themeSettingProvider.notifier).update((state) {
      final color = preset.color;
      final primaryColors = color == null || state.primaryColors.contains(color)
          ? state.primaryColors
          : [...state.primaryColors, color];
      return state.copyWith(
        primaryColor: color,
        primaryColors: primaryColors,
        colorStyle: preset.colorStyle,
        pureBlack: preset.pureBlack,
        liquidGlass: preset.liquidGlass,
        sidebarBlur: preset.sidebarBlur,
      );
    });
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final themeProps = ref.watch(themeSettingProvider);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        InfoHeader(info: Info(label: '主题皮肤', glyph: AppGlyphs.palette)),
        Padding(
          padding: context.listInsets.page(top: infoSectionContentGap),
          child: Wrap(
            spacing: 12,
            runSpacing: 12,
            children: [
              for (final preset in skinPresets)
                _SkinCard(
                  preset: preset,
                  selected: preset.matches(themeProps),
                  onPressed: () => _apply(ref, preset),
                ),
              _SkinCard(
                preset: followSystemSkin,
                selected: followSystemSkin.matches(themeProps),
                onPressed: () => _apply(ref, followSystemSkin),
              ),
            ],
          ),
        ),
      ],
    );
  }
}

class _SkinCard extends StatelessWidget {
  const _SkinCard({
    required this.preset,
    required this.selected,
    required this.onPressed,
  });

  static const _width = 74.0;
  static const _height = 50.0;
  static const _clear = Color(0x00000000);
  static const _white = Color(0xFFFFFFFF);
  static const _black = Color(0xFF000000);

  final SkinPreset preset;
  final bool selected;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) {
    final colorScheme = context.colorScheme;
    final color = preset.color == null
        ? colorScheme.primary
        : Color(preset.color!);
    // White reads on a dark fill and black on a light one.
    final ink = color.computeLuminance() < 0.5 ? _white : _black;
    return GestureDetector(
      behavior: HitTestBehavior.opaque,
      onTap: onPressed,
      child: SizedBox(
        width: _width,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: _width,
              height: _height,
              padding: const EdgeInsets.all(8),
              decoration: BoxDecoration(
                borderRadius: BorderRadius.circular(14),
                gradient: LinearGradient(
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                  colors: [color, color.withValues(alpha: 0.55)],
                ),
                border: Border.all(
                  color: selected ? colorScheme.onSurface : _clear,
                  width: 2,
                ),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Container(
                    width: 14,
                    height: 14,
                    decoration: BoxDecoration(
                      color: ink.withValues(alpha: 0.85),
                      shape: BoxShape.circle,
                    ),
                  ),
                  Container(
                    width: 34,
                    height: 5,
                    decoration: BoxDecoration(
                      color: ink.withValues(alpha: 0.35),
                      borderRadius: BorderRadius.circular(3),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 6),
            Text(
              preset.name,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: TextStyle(
                fontSize: 11,
                color: selected
                    ? colorScheme.onSurface
                    : colorScheme.onSurfaceVariant,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
