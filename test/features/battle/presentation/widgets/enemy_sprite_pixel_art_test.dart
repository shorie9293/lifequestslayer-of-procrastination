import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:rpg_todo/domain/models/task.dart';
import 'package:rpg_todo/features/battle/presentation/widgets/enemy_sprite.dart';

void main() {
  testWidgets('スプライト画像は FilterQuality.none（ニアレスト）で描画される', (tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: Center(
            child: EnemySprite(
              rank: QuestRank.B,
              imagePath:
                  'assets/sprites/characters/warriors/warrior_blue_hair_sword.png',
            ),
          ),
        ),
      ),
    );
    await tester.pump();

    final images = tester.widgetList<Image>(find.byType(Image));
    expect(images, isNotEmpty, reason: 'スプライト画像が1枚は描画される');
    expect(
      images.every((i) => i.filterQuality == FilterQuality.none),
      isTrue,
      reason: 'ドット絵をぼかさないためニアレスト補間であること',
    );
  });
}
