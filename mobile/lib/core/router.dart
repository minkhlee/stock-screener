import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:stock_screener/features/compare/compare_screen.dart';
import 'package:stock_screener/features/home/home_shell.dart';
import 'package:stock_screener/features/screener/screener_screen.dart';
import 'package:stock_screener/features/stock_detail/stock_detail_screen.dart';

final routerProvider = Provider<GoRouter>((ref) {
  return GoRouter(
    initialLocation: '/home',
    routes: [
      StatefulShellRoute.indexedStack(
        builder: (context, state, navigationShell) {
          return HomeShell(navigationShell: navigationShell);
        },
        branches: [
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/home',
                builder: (context, state) => const ScreenerScreen(strategy: 'overall'),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/strategies',
                builder: (context, state) => const StrategiesTab(),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/filter',
                builder: (context, state) => const FilterScreen(),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/compare',
                builder: (context, state) => const CompareScreen(),
              ),
            ],
          ),
        ],
      ),
      GoRoute(
        path: '/stock/:symbol',
        builder: (context, state) {
          final symbol = state.pathParameters['symbol']!;
          return StockDetailScreen(symbol: symbol);
        },
      ),
      GoRoute(
        path: '/screener/:strategy',
        builder: (context, state) {
          final strategy = state.pathParameters['strategy']!;
          return ScreenerScreen(strategy: strategy);
        },
      ),
    ],
  );
});
