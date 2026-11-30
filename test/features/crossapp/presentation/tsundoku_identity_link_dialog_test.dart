import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:hive/hive.dart';
import 'package:rpg_todo/features/crossapp/presentation/tsundoku_identity_link_dialog.dart';

/// キーボード表示時の実測試練。
///
/// 実機の小画面（論理 360x640dp / dpr 3.0）でキーボード 300dp が出た状態を再現し、
/// (a) RenderFlex overflow 例外が出ないこと、(b) 決定（連携する）ボタンが
/// 可視域下端 340dp 以内にあり、タップ可能であることを検証する。
void main() {
  late Directory tempDir;

  setUpAll(() async {
    // 連携ボタンは Hive へ保存する。テストでは一時ディレクトリで Hive を初期化する。
    tempDir = await Directory.systemTemp.createTemp('rpg_task_tsundoku_link');
    Hive.init(tempDir.path);
  });

  tearDownAll(() async {
    await Hive.close();
    if (tempDir.existsSync()) {
      await tempDir.delete(recursive: true);
    }
  });

  Future<void> pumpDialog(WidgetTester tester) async {
    await tester.pumpWidget(
      MaterialApp(
        theme: ThemeData.dark(),
        home: Scaffold(
          body: Builder(
            builder: (context) => ElevatedButton(
              onPressed: () => showDialog<String>(
                context: context,
                builder: (_) =>
                    const TsundokuIdentityLinkDialog(currentUserId: 'a1b2c3d4'),
              ),
              child: const Text('open'),
            ),
          ),
        ),
      ),
    );
    await tester.tap(find.text('open'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 350));
  }

  testWidgets(
      'キーボード表示時(360x640/dpr3/inset300)でもoverflowせず連携するボタンが可視・タップ可能',
      (tester) async {
    tester.view.physicalSize = const Size(360 * 3, 640 * 3);
    tester.view.devicePixelRatio = 3.0;
    tester.view.viewInsets = const FakeViewPadding(bottom: 300 * 3);
    tester.view.padding = FakeViewPadding.zero;
    addTearDown(tester.view.reset);

    final errors = <FlutterErrorDetails>[];
    final previousOnError = FlutterError.onError;
    FlutterError.onError = errors.add;

    await pumpDialog(tester);

    FlutterError.onError = previousOnError;

    // (a) RenderFlex overflow 例外が出ないこと
    final overflows = errors
        .where((e) => e.exceptionAsString().contains('overflowed'))
        .toList();
    expect(overflows, isEmpty,
        reason: overflows.map((e) => e.exceptionAsString()).join('\n'));

    // (b) 決定ボタンが可視域（640-300=340dp）内にあり、タップ可能であること
    final link = find.widgetWithText(ElevatedButton, '連携する');
    expect(link, findsOneWidget);
    final rect = tester.getRect(link);
    expect(rect.bottom, lessThanOrEqualTo(340.0));
    expect(rect.top, greaterThanOrEqualTo(0.0));
    expect(link.hitTestable(), findsOneWidget);

    // タップが確定処理へ届き、ダイアログが閉じること（ID は 8 桁で有効）。
    // 保存は Hive の実 I/O を伴うため、実イベントループで待つ。
    await tester.runAsync(() async {
      await tester.tap(link);
      await Future<void>.delayed(const Duration(milliseconds: 100));
    });
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 400));

    expect(find.byType(TsundokuIdentityLinkDialog), findsNothing);
  });
}
